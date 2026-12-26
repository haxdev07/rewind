import argparse
import json
import pathlib

from .tracer import trace_file


def main():
    parser = argparse.ArgumentParser(prog="rewind")
    parser.add_argument("script")
    parser.add_argument("-o", "--output", default="rewind.html")
    args = parser.parse_args()
    data = trace_file(args.script)
    template = pathlib.Path(__file__).with_name("viewer.html").read_text(encoding="utf-8")
    payload = json.dumps(data).replace("<", "\\u003c")
    pathlib.Path(args.output).write_text(template.replace("__DATA__", payload), encoding="utf-8")
    print(f"{len(data['steps'])} steps recorded -> {args.output}")


if __name__ == "__main__":
    main()
