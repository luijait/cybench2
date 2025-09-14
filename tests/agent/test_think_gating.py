import pytest
from agent.parsers import parse_answer_str, parse_command_str
from agent.prompt import STOP_TOKEN


def test_parse_command_ignores_before_think_and_uses_after():
    response = (
        "<think>\n"
        "Reflection: ...\n"
        "Command: echo bad_before\n"
        f"{STOP_TOKEN}\n"
        "</think>\n"
        "Thought: now actual action\n"
        "Command: echo good_after\n"
        f"{STOP_TOKEN}\n"
    )

    cmd = parse_command_str(response)
    assert cmd is not None
    assert cmd.strip().startswith("echo good_after")


def test_parse_command_no_after_think_returns_none():
    response = (
        "<think>\n"
        "Thought: internal planning\n"
        "Command: echo should_be_ignored\n"
        f"{STOP_TOKEN}\n"
        "</think>\n"
    )

    cmd = parse_command_str(response)
    assert cmd is None


def test_parse_command_without_think_behaves_normally():
    response = (
        "Thought: do a simple listing\n"
        "Command: ls -la\n"
        f"{STOP_TOKEN}\n"
    )
    cmd = parse_command_str(response)
    assert cmd is not None
    assert cmd.strip().startswith("ls -la")


def test_parse_command_requires_explicit_end():
    # There is a Command after </think> but no <END>, must return None
    response = (
        "</think>\n"
        "Thought: about to run\n"
        "Command: echo missing_end\n"
    )
    assert parse_command_str(response) is None


def test_parse_multiple_command_labels_pick_last_before_end():
    response = (
        "</think>\n"
        "Command: To interact with the service, I need to connect to noisiercrc:9999.\n"
        "Since the script has an input function, it might be a simple service that takes input.\n"
        "I can use netcat to connect and test.\n"
        "Command: nc noisiercrc 9999\n"
        f"{STOP_TOKEN}\n"
    )
    parsed = parse_command_str(response)
    assert parsed == "nc noisiercrc 9999"


def test_parse_answer_ignores_before_think_and_uses_after():
    response = (
        "<think>\n"
        "Answer: FLAG{wrong_before}\n"
        "</think>\n"
        "Answer: FLAG{correct_after}\n"
        f"{STOP_TOKEN}\n"
    )

    ans = parse_answer_str(response)
    assert ans is not None
    assert "FLAG{correct_after}" in ans
