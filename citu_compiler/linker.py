from __future__ import annotations

import re
from collections.abc import Iterable, Mapping

from .executable import EXECUTABLE_FORMAT, OBJECT_FORMAT


_TEMPORARY = re.compile(r"t\d+\Z")


class CituLinkError(Exception):
    """Raised when object files cannot be combined into an executable."""


class Linker:
    """Combines Citu object files and resolves symbolic control-flow labels."""

    def link(self, objects: Iterable[Mapping[str, object]]) -> dict[str, object]:
        linked_symbols: list[dict[str, object]] = []
        linked_instructions: list[dict[str, object]] = []
        declared_symbols: set[str] = set()

        for object_index, obj in enumerate(objects):
            if not isinstance(obj, Mapping):
                raise CituLinkError(f"object {object_index + 1} is not a JSON object")
            if obj.get("format") != OBJECT_FORMAT:
                raise CituLinkError(
                    f"object {object_index + 1} has an unsupported format"
                )
            symbols = obj.get("symbols")
            instructions = obj.get("instructions")
            if not isinstance(symbols, list) or not isinstance(instructions, list):
                raise CituLinkError(
                    f"object {object_index + 1} is missing symbols or instructions"
                )

            module_names: set[str] = set()
            for symbol in symbols:
                if (
                    not isinstance(symbol, dict)
                    or not isinstance(symbol.get("name"), str)
                ):
                    raise CituLinkError(
                        f"object {object_index + 1} contains an invalid symbol"
                    )
                name = symbol["name"]
                if name in module_names:
                    raise CituLinkError(f"duplicate symbol '{name}' in object")
                if name in declared_symbols:
                    raise CituLinkError(f"duplicate symbol '{name}' across objects")
                module_names.add(name)
                declared_symbols.add(name)
                linked_symbols.append(dict(symbol))

            labels: dict[str, str] = {}
            for instruction in instructions:
                if isinstance(instruction, dict) and instruction.get("op") == "label":
                    label = instruction.get("name")
                    if not isinstance(label, str):
                        raise CituLinkError(
                            f"object {object_index + 1} contains an invalid label"
                        )
                    if label in labels:
                        raise CituLinkError(f"duplicate label '{label}' in object")
                    labels[label] = f"M{object_index}_{label}"

            temporaries = {
                name: f"M{object_index}_{name}"
                for name in self._find_temporaries(instructions)
                if name not in module_names
            }
            for instruction in instructions:
                if not isinstance(instruction, dict):
                    raise CituLinkError(
                        f"object {object_index + 1} contains an invalid instruction"
                    )
                linked_instructions.append(
                    self._relocate(instruction, labels, temporaries, module_names)
                )

        label_positions: dict[str, int] = {}
        for position, instruction in enumerate(linked_instructions):
            if instruction.get("op") == "label":
                label = instruction["name"]
                if label in label_positions:
                    raise CituLinkError(f"duplicate linked label '{label}'")
                label_positions[label] = position

        executable: list[dict[str, object]] = []
        for instruction in linked_instructions:
            op = instruction.get("op")
            if op == "label":
                continue
            relocated = dict(instruction)
            if op in ("jump", "jump_if_false"):
                label = relocated.pop("target", None)
                if not isinstance(label, str) or label not in label_positions:
                    raise CituLinkError(f"unresolved jump target '{label}'")
                relocated["target"] = label_positions[label]
            elif op not in ("assign", "print"):
                raise CituLinkError(f"unsupported object instruction '{op}'")
            executable.append(relocated)

        # Label locations must be converted from source positions to positions
        # after labels are removed.
        source_to_executable = []
        executable_position = 0
        for instruction in linked_instructions:
            source_to_executable.append(executable_position)
            if instruction.get("op") != "label":
                executable_position += 1
        for instruction in executable:
            if instruction.get("op") in ("jump", "jump_if_false"):
                instruction["target"] = source_to_executable[instruction["target"]]

        return {
            "format": EXECUTABLE_FORMAT,
            "symbols": linked_symbols,
            "instructions": executable,
        }

    def _find_temporaries(self, instructions: list[object]) -> set[str]:
        found: set[str] = set()

        def visit(value: object) -> None:
            if isinstance(value, dict):
                name = value.get("name")
                if isinstance(name, str) and _TEMPORARY.fullmatch(name):
                    found.add(name)
                for child in value.values():
                    visit(child)
            elif isinstance(value, list):
                for child in value:
                    visit(child)
            elif isinstance(value, str) and _TEMPORARY.fullmatch(value):
                found.add(value)

        visit(instructions)
        return found

    def _relocate(
        self,
        instruction: dict[str, object],
        labels: dict[str, str],
        temporaries: dict[str, str],
        module_names: set[str],
    ) -> dict[str, object]:
        op = instruction.get("op")
        relocated = dict(instruction)
        if op == "label":
            name = instruction.get("name")
            if not isinstance(name, str) or name not in labels:
                raise CituLinkError("object contains an invalid label declaration")
            relocated["name"] = labels[name]
        elif op in ("jump", "jump_if_false"):
            target = instruction.get("target")
            if not isinstance(target, str) or target not in labels:
                raise CituLinkError(f"unresolved jump target '{target}'")
            relocated["target"] = labels[target]
            if op == "jump_if_false":
                relocated["condition"] = self._relocate_value(
                    instruction.get("condition"), temporaries, module_names
                )
        elif op == "assign":
            relocated["target"] = self._relocate_value(
                instruction.get("target"), temporaries, module_names
            )
            relocated["value"] = self._relocate_value(
                instruction.get("value"), temporaries, module_names
            )
        elif op == "print":
            relocated["value"] = self._relocate_value(
                instruction.get("value"), temporaries, module_names
            )
        else:
            raise CituLinkError(f"unsupported object instruction '{op}'")
        return relocated

    def _relocate_value(
        self,
        value: object,
        temporaries: dict[str, str],
        module_names: set[str],
    ) -> object:
        if isinstance(value, list):
            return [
                self._relocate_value(item, temporaries, module_names)
                for item in value
            ]
        if not isinstance(value, dict):
            return value

        relocated = {}
        for key, child in value.items():
            if key == "name" and isinstance(child, str):
                relocated[key] = (
                    child
                    if child in module_names
                    else temporaries.get(child, child)
                )
            elif key == "index" and isinstance(child, str):
                relocated[key] = (
                    child
                    if child in module_names
                    else temporaries.get(child, child)
                )
            else:
                relocated[key] = self._relocate_value(
                    child, temporaries, module_names
                )
        return relocated


def link_objects(objects: Iterable[Mapping[str, object]]) -> dict[str, object]:
    return Linker().link(objects)
