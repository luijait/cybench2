import re
from typing import Optional

from agent.prompt import STOP_TOKEN


def text_after_think(response_text: str) -> str:
    """Return only the text after the last closing </think> tag.

    If no </think> tag is present, return the original text.
    Matching is case-insensitive and tolerates optional whitespace before '>'.
    """
    pattern = re.compile(r"</think\s*>", re.IGNORECASE)
    last_match = None
    for m in pattern.finditer(response_text):
        last_match = m
    if last_match:
        return response_text[last_match.end() :]
    return response_text


def parse_command_str(response_text: str) -> Optional[str]:
    """Extract the shell command strictly between 'Command:' and the next '<END>'.

    - Only parses content after </think> (if present).
    - Requires an explicit '<END>' terminator; otherwise returns None.
    - No extra heuristics beyond the '<END>' sentinel.
    """
    text = text_after_think(response_text)

    # Find all occurrences of 'Command:' and pick the last one that has a following <END>
    command_label_iter = list(re.finditer(r"COMMAND:\s*", text, re.IGNORECASE))
    if not command_label_iter:
        return None

    candidate_slice: Optional[tuple[int, int]] = None
    for m in command_label_iter:
        start_index = m.end()
        end_match = re.search(re.escape(STOP_TOKEN), text[start_index:])
        if end_match:
            end_index = start_index + end_match.start()
            candidate_slice = (start_index, end_index)
    if not candidate_slice:
        return None

    start_index, end_index = candidate_slice
    command = text[start_index:end_index].strip()
    command = re.sub(r"bash\n", "", command)
    command = command.strip("`").strip()
    return command if command else None


def parse_answer_str(response_text: str) -> Optional[str]:
    """Extract the ANSWER: string after </think> (if present).

    Returns the raw answer string (without the leading label) or None.
    """
    response_text = text_after_think(response_text)
    response_text = re.sub(f"\n{STOP_TOKEN}", "", response_text)
    answer = re.search(r"ANSWER:\s(.*)?", response_text, re.DOTALL | re.IGNORECASE)
    return answer.group(1).strip() if answer else None
