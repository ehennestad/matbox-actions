## Motivation

Fix the sign of parsed numbers.

```matlab
% Not under Examples, so not run
disp("motivation")
```

## Examples

### Negative numbers

```matlab setup
text = "-3";
```

**Before** the parser drops the sign.

```matlab before
fprintf("value: %d\n", parse(text))
```

```text
value: 3
```

**After** the sign is kept.

```matlab after
fprintf("value: %d\n", parse(text))
```

```text
value: -30
```

### Display only

```matlab
disp(parse("7"))
```

Before:

```
     7
```

After:

```
7
```

### New function

```matlab after no-compare
disp(datetime("now"))
```

```matlab no-run
plot(1:10)
```

```python
print("not matlab")
```

## How to test

```matlab
fprintf("ok: %d\n", parse("1") == 1)
```

## Checklist

```matlab
disp("not run either")
```
