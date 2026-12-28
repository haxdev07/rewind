import argparse
import json
import pathlib

from .tracer import trace_file


def main():
    parser = argparse.ArgumentParser(prog="rewind")
    parser.add_argument("script")
    parser.add_argument("-o", "--output", default="rewind.html")
    parser.add_argument("--steps", type=int, default=5000,
                        help="how many of the latest steps to keep")
    parser.add_argument("script_args", nargs=argparse.REMAINDER,
                        help="arguments passed to your script")
    args = parser.parse_args()
    if args.steps < 1:
        parser.error("--steps must be at least 1")
    data = trace_file(args.script, args.steps, args.script_args)
    template = pathlib.Path(__file__).with_name("viewer.html").read_text(encoding="utf-8")
    payload = json.dumps(data).replace("<", "\\u003c")
    pathlib.Path(args.output).write_text(template.replace("__DATA__", payload), encoding="utf-8")
    if data["error"]:
        print(f"Script ended with {data['error']}")
    print(f"{len(data['steps'])} steps recorded -> {args.output}")


if __name__ == "__main__":
    main()
