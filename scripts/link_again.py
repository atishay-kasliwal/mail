from pathlib import Path


def old(script, arguments, status):
    if status:
        return
    to = Path(__file__).resolve().parent.parent / "target/old/flectar-mail"
    to.parent.mkdir(parents=True, exist_ok=True)
    arguments = list(arguments)
    arguments[arguments.index("-o") + 1] = str(to)
    script["USED_FUNCTIONS"] = script["USED_FUNCTIONS"].with_name("used-functions-old.txt")
    if script["link"](arguments):
        raise SystemExit("link_again: the program with the old list was not linked")
