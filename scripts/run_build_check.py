"""Run build checks with a finite deadline instead of hanging on headless dialogs."""
import argparse
import subprocess
import sys

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--label",required=True)
    parser.add_argument("--timeout",type=int,required=True)
    parser.add_argument("command",nargs=argparse.REMAINDER)
    args=parser.parse_args()
    command=args.command[1:] if args.command[:1]==["--"] else args.command
    if not command:parser.error("a command is required after --")
    try:
        completed=subprocess.run(command,timeout=args.timeout,check=False)
    except subprocess.TimeoutExpired:
        print(f"{args.label} timed out after {args.timeout} seconds; build stopped. Review the terminal output before opening the application.",file=sys.stderr,flush=True)
        return 124
    return completed.returncode

if __name__=="__main__":
    sys.exit(main())
