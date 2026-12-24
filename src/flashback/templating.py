from jinja2 import Environment, PackageLoader, select_autoescape

env = Environment(loader=PackageLoader("flashback"), autoescape=select_autoescape())
