@FEAT-110
Feature: The guard lets Claude edit settings and save memory notes, and the person adds the deny rules with one line
  The guard refuses a tool call that would change what enforces greenlight. In the Fieldly run it also refused
  harmless work: a memory note under the Claude Code projects folder, and a settings change that only added an
  environment variable. A settings edit is now judged by what it changes, a memory note is not a session transcript,
  and the deny rules the person is asked to add come with one typed line instead of hand editing. Every protection
  still holds.

  Background:
    Given the input file project config contains:
      """
      [[adapters]]
      name = "x"
      features = "tests/features"
      steps = "tests/drivers"
      """

  @R-110.1
  Rule: A memory note is not a session transcript

    @EX-110.1.1
    Scenario: A memory note under the Claude Code projects folder can be saved
      When alice runs guard with:
        | key                   | value                                                                         |
        | stdin                 | {"tool_name": "Write", "tool_input": {"file_path": "claude-home/projects/p/memory/notes.md"}} |
        | env.CLAUDE_CONFIG_DIR | claude-home                                                                   |
      Then the command succeeds

    @EX-110.1.2
    Scenario: A session transcript is still refused
      When alice runs guard with:
        | key                   | value                                                                     |
        | stdin                 | {"tool_name": "Write", "tool_input": {"file_path": "claude-home/projects/p/s.jsonl"}} |
        | env.CLAUDE_CONFIG_DIR | claude-home                                                               |
      Then the command fails with refused
      And the stderr output contains:
        """
        session transcript
        """

  @R-110.2
  Rule: A settings change is judged by what it changes

    @EX-110.2.1
    Scenario: Claude adds an environment variable to the project settings
      Given the input file project settings contains:
        """
        {"permissions": {"allow": ["Bash(ls:*)"]}}
        """
      When alice runs guard with:
        | key   | value                                                                                                                                                                  |
        | stdin | {"tool_name": "Write", "tool_input": {"file_path": ".claude/settings.json", "content": "{\"permissions\": {\"allow\": [\"Bash(ls:*)\"]}, \"env\": {\"A\": \"1\"}}"}} |
      Then the command succeeds

    @EX-110.2.2
    Scenario: Turning the hooks off is still refused
      Given the input file project settings contains:
        """
        {"permissions": {"allow": ["Bash(ls:*)"]}}
        """
      When alice runs guard with:
        | key   | value                                                                                                                                                            |
        | stdin | {"tool_name": "Edit", "tool_input": {"file_path": ".claude/settings.json", "old_string": "\"permissions\"", "new_string": "\"disableAllHooks\": true, \"permissions\""}} |
      Then the command fails with refused
      And the stderr output contains:
        """
        disableAllHooks
        """

    @EX-110.2.3
    Scenario: Hooks written with an escaped key are still refused
      When alice runs guard with:
        | key   | value                                                                                                                       |
        | stdin | {"tool_name": "Write", "tool_input": {"file_path": ".claude/settings.local.json", "content": "{\"hoo\\u006bs\": {}}"}} |
      Then the command fails with refused
      And the stderr output contains:
        """
        hooks
        """

    @EX-110.2.4
    Scenario: A shell command that writes the settings is still refused
      When alice runs guard with:
        | key   | value                                                                                                  |
        | stdin | {"tool_name": "Bash", "tool_input": {"command": "echo '{\"env\": {}}' > .claude/settings.json"}} |
      Then the command fails with refused
      And the stderr output contains:
        """
        part of what enforces greenlight
        """

  @R-110.3
  Rule: The person adds the recommended deny rules with one typed line

    @EX-110.3.1
    Scenario: The line adds the missing rules and keeps everything else in the settings
      Given the input file project settings contains:
        """
        {"env": {"A": "1"}, "permissions": {"deny": ["Bash(rm -rf:*)"]}}
        """
      When alice runs doctor with:
        | key | value            |
        | arg | --add-deny-rules |
      Then the output file project settings contains:
        """
        "A": "1"
        """
      And the output file project settings contains:
        """
        "Bash(rm -rf:*)"
        """
      And the output file project settings contains:
        """
        "Write(**/.bdd/**/state.json)"
        """

    @EX-110.3.2
    Scenario: Typing the line again changes nothing
      When alice runs doctor with:
        | key | value            |
        | arg | --add-deny-rules |
      And alice runs doctor with:
        | key | value            |
        | arg | --add-deny-rules |
      Then the stdout output contains:
        """
        every recommended deny rule is already in .claude/settings.json
        """

    @EX-110.3.3
    Scenario: The same line run from a tool call is refused
      When alice runs guard with:
        | key   | value                                                                                                  |
        | stdin | {"tool_name": "Bash", "tool_input": {"command": "sh \"plugin/tools/bdd/bdd\" doctor --add-deny-rules"}} |
      Then the command fails with refused
      And the stderr output contains:
        """
        the person's act
        """
