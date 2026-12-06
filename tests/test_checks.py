import json

from labkit.checks import Synth


def test_state_machines_parse_definitions_with_placeholders(tmp_path):
    definition = {
        "Fn::Join": [
            "",
            ['{"StartAt":"Save","States":{"Save":{"Type":"Task","Arguments":{"TableName":"', {"Ref": "Table"}, '"}}}}'],
        ]
    }
    template = {
        "Resources": {
            "Machine": {"Type": "AWS::StepFunctions::StateMachine", "Properties": {"DefinitionString": definition}},
            "Table": {"Type": "AWS::DynamoDB::GlobalTable", "Properties": {}},
        }
    }
    (tmp_path / "Demo.template.json").write_text(json.dumps(template))
    machines = Synth(ok=True, output="", outdir=tmp_path).state_machines("Demo")
    assert list(machines) == ["Machine"]
    assert machines["Machine"]["States"]["Save"]["Arguments"]["TableName"] == "<token>"
