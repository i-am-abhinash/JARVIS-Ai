from jarvis.core.command_parser import CommandParser

def test_parse_open():
    parser = CommandParser()
    actions = parser.parse("open vs code")
    assert len(actions) == 1
    assert actions[0]["action"] == "open"
    assert actions[0]["target"] == "vs code"

def test_parse_search():
    parser = CommandParser()
    actions = parser.parse("search for python tutorials")
    assert len(actions) == 1
    assert actions[0]["action"] == "search"
    assert actions[0]["target"] == "for python tutorials"

def test_parse_delete_needs_confirmation():
    parser = CommandParser()
    actions = parser.parse("kill rogue_process")
    assert len(actions) == 1
    assert actions[0]["action"] == "delete"
    assert actions[0]["target"] == "rogue_process"
    assert actions[0]["needs_confirmation"] is True

def test_parse_close_disambiguation():
    parser = CommandParser()
    actions = parser.parse("close vs code")
    assert len(actions) == 1
    assert actions[0]["action"] == "close"
    assert actions[0]["target"] == "vs code"
    assert actions[0]["needs_confirmation"] is False

def test_parse_screenshot():
    parser = CommandParser()
    actions = parser.parse("screenshot")
    assert len(actions) == 1
    assert actions[0]["action"] == "screenshot"
    assert actions[0]["target"] == ""

def test_parse_chat_fallback():
    parser = CommandParser()
    actions = parser.parse("how are you doing today?")
    assert len(actions) == 1
    assert actions[0]["action"] == "chat"
    assert actions[0]["target"] == "how are you doing today?"

def test_parse_multiple_commands():
    parser = CommandParser()
    actions = parser.parse("open vs code and search python tutorials")
    assert len(actions) == 2
    assert actions[0]["action"] == "open"
    assert actions[1]["action"] == "search"
