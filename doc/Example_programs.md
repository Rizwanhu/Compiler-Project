# 1. Example Programs (3)

Source files are in `doc/examples/`.

## Example 1: first zero in an array (`example1_first_zero.citu`)
Shows: typed declarations, arrays, `jabtak`, `agar`, `nikal`, `medalo`, `=` as equality.
Expected output: `2`

```
// Example 1: find the index of the first zero in an array
int16 a[5];
int32 SIZE medalo 5;
int32 i medalo 0;
int32 pos medalo -1;

a[0] medalo 4;
a[1] medalo 7;
a[2] medalo 0;
a[3] medalo 9;
a[4] medalo 1;

jabtak (i < SIZE) shro
    agar (a[i] = 0) shro
        pos medalo i;
        nikal;
    khatam
    i medalo (i + 1);
khatam

likho(pos);
```

## Example 2: sum and average (`example2_sum_average.citu`)
Shows: `real`, int-to-real promotion, declaration without initializer.
Expected output: `55` then `5.5`

```
// Example 2: sum of 1..10 and average using real
int32 n medalo 10;
int32 i medalo 1;
int32 sum medalo 0;
real avg;

jabtak (i <= n) shro
    sum medalo sum + i;
    i medalo i + 1;
khatam

avg medalo sum / 10.0;
likho(sum);
likho(avg);
```

## Example 3: even count and grade (`example3_even_count_grade.citu`)
Shows: unsigned types, `char`, `%`, `agar ... warna`, `aur`, nested blocks.
Expected output: `5` then `A`

```
// Example 3: count evens up to 10 and pick a grade
uint16 count medalo 0;
uint16 i medalo 1;
char grade;

jabtak (i <= 10) shro
    agar ((i % 2) = 0) shro
        count medalo count + 1;
    khatam
    i medalo i + 1;
khatam

agar (count >= 5 aur count < 100) shro
    grade medalo 'A';
khatam warna shro
    grade medalo 'B';
khatam

likho(count);
likho(grade);
```
