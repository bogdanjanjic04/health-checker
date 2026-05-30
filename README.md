# health-checker

A command-line tool that polls a list of URLs on a schedule, records HTTP status codes and response times, and logs every result to a file. When a URL goes down, the tool reports it immediately in the terminal output.

## Requirements

- Python 3.10+
- [requests](https://pypi.org/project/requests/)

Install the dependency:
```
pip install requests
```

## Usage

```
python checker.py --urls URL [URL ...] [options]
python checker.py --url-file FILE [options]
```

### Arguments

| Argument | Default | Description |
|---|---|---|
| `--urls` | required* | One or more URLs to check |
| `--url-file` | required* | Text file with one URL per line |
| `--interval` | `30` | Seconds between polling cycles |
| `--timeout` | `10` | Per-request timeout in seconds |
| `--output` | `health.log` | Path to the output log file |
| `--count` | `0` | Number of cycles to run. `0` runs until Ctrl+C |

*Provide either `--urls` or `--url-file`, not both.

### Examples

Check two URLs every 30 seconds:
```
python checker.py --urls https://example.com https://canonical.com
```

Load URLs from a file, poll every 60 seconds, run 10 cycles:
```
python checker.py --url-file targets.txt --interval 60 --count 10
```

URL file format (one URL per line, lines starting with `#` are ignored):
```
# production services
https://example.com
https://api.example.com/health
```

## Terminal output

```
Checking 2 URL(s) every 30s. Writing to health.log.

--- Cycle 1 ---
[2026-05-26T14:00:00Z] OK    200    142.3ms  https://example.com
[2026-05-26T14:00:01Z] DOWN  ---        ---  https://down.example.com  Connection error: ...
```

## Log format

Each result is one JSON line in the log file:

```json
{
  "url": "https://example.com",
  "timestamp": "2026-05-26T14:00:00Z",
  "status_code": 200,
  "response_time_ms": 142.3,
  "healthy": true,
  "error": ""
}
```

Failed requests set `status_code` and `response_time_ms` to `null` and populate `error`.

## Why this exists

Uptime monitoring is one of the three pillars of observability alongside metrics and logs. This tool implements the polling and recording layer that production systems like Prometheus Blackbox Exporter provide, built from scratch using only the `requests` library.
