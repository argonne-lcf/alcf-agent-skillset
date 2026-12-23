import ast
import os
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
TEST_ROOT = Path(os.environ.get("ALCF_SKILLSET_ROOT", REPO_ROOT))
REMOTE_BASH = TEST_ROOT / "remote-bash" / "remote_bash.py"


def load_ast():
    return ast.parse(REMOTE_BASH.read_text(encoding="utf-8"), filename=str(REMOTE_BASH))


def find_function(tree, name):
    return next(node for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name)


class RemoteBashContractTests(unittest.TestCase):
    def test_endpoint_map_uses_official_alcf_uuids(self):
        tree = load_ast()
        assignment = next(
            node for node in tree.body
            if isinstance(node, ast.Assign)
            and any(isinstance(target, ast.Name) and target.id == "EP_MAP" for target in node.targets)
        )
        endpoints = ast.literal_eval(assignment.value)

        self.assertEqual(endpoints["polaris"], "9a947ba5-f537-4681-acf3-cc66485aadec")
        self.assertEqual(endpoints["crux"], "fd8b54bb-9452-411d-8e3a-09408156a886")

    def test_account_is_a_required_typer_option(self):
        main = find_function(load_ast(), "main")
        arguments = main.args.args
        account = next(arg for arg in arguments if arg.arg == "account")
        default = main.args.defaults[arguments.index(account) - (len(arguments) - len(main.args.defaults))]

        assert isinstance(default, ast.Call), "--account must use typer.Option(...)"
        assert isinstance(default.func, ast.Name)
        self.assertEqual(default.func.id, "Option")
        self.assertTrue(default.args, "typer.Option must have a required default")
        assert isinstance(default.args[0], ast.Constant)
        self.assertIs(default.args[0].value, Ellipsis)


if __name__ == "__main__":
    unittest.main()
