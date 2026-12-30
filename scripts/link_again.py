from pathlib import Path


def old(script, arguments, status):
    if status or not arguments[arguments.index("-o") + 1].split("/")[-1].startswith("flectar_mail-"):
        return
    Path("target/old").mkdir(parents=True, exist_ok=True)
    arguments = list(arguments)
    arguments[arguments.index("-o") + 1] = "target/old/flectar-mail"
    script["USED_FUNCTIONS"] = script["USED_FUNCTIONS"].with_name("used-functions-old.txt")
    script["link"](arguments)
