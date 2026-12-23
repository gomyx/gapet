# Querying JSON with gapet

gapet is a command-line tool for pulling values out of JSON, filtering records and reshaping them into the form you need. This walkthrough uses `orders.json`, three orders with nested customer data.

## 1. Pick a field

A path walks into the document. `[]` means every element.

```console
$ python3 jq_lite.py '.orders[].customer.city' orders.json --format lines
Leeds
Porto
Porto
```

## 2. Keep only some records

`--where` compares a path inside each record against a value. Here, count the orders that have a `gift` tag:

```console
$ python3 jq_lite.py '.orders[]' orders.json --where 'tags[]==gift' --count
2
```

Operators are `== != > >= < <=` and `~` for a regular expression search. The right side is read as JSON when it parses (`40`, `true`, `"7"`), otherwise as plain text. Repeating `--where` means all conditions must hold. With `[]` on the left, one matching element is enough.

## 3. Reshape and sort

`--select` builds a new object per record. A plain name copies the field; `new=deep.path` renames it. `--sort` orders by any path of the input records, before selection.

```console
$ python3 jq_lite.py '.orders[]' orders.json --where 'status==paid' \
    --select id,total,city=customer.city --sort total --desc --format tsv
id	total	city
A3	99	Porto
A1	40.5	Leeds
```

Choose the output with `--format`: `json` (default, an indented array), `lines` (one compact value per line) or `tsv` (tab separated with a header, ready for a spreadsheet).

## Path grammar

| Form | Selects |
|---|---|
| `.` | the whole document |
| `.a.b` | nested keys |
| `.a[0]`, `.a[-1]` | by index, negative from the end |
| `.a[]` | each array element or object value |
| `["odd key.name"]` | keys with spaces or dots |

A path that does not exist yields nothing, not an error. In `--select` it becomes `null`, and only the first match is taken.

## Exit codes and limits

`0` with results, `1` when nothing matched, `2` for a bad path, condition or JSON document:

```console
$ python3 jq_lite.py '.orders[' orders.json
jq_lite: bad path '.orders[' at position 7
```

Omit the file name to read standard input. The whole document is loaded into memory, and newline-delimited JSON is not accepted. There are no arithmetic, grouping or pipeline expressions; for those, write a few lines of Python. Sorting a field that mixes strings and numbers is an error.

## Putting it in a pipeline

Because `lines` prints strings without quotes, results feed straight into other commands, for example `--format lines | sort | uniq -c` to tally the cities above. With `tsv`, values that are not plain strings, or that contain a tab or newline, are written as JSON so that every record stays on one row. The header comes from the field names of the first record, so use `--select` when records differ in shape.

With `--count` the number of matching records is printed instead of the records, after all `--where` filters have been applied.
