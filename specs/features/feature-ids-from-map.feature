@FEAT-119
Feature: A feature of the product map is started under the id the map gives it
  When the product stage has produced a feature map, the design inventory names each screen's feature by the map's id.
  A feature built under any other id would find the wrong screens, so the person is told which map feature comes next
  and is warned when they start a feature the map does not list. A project without a map is not affected.

  Background:
    Given the input file project config contains:
      """
      [[adapters]]
      name = "x"
      features = "features"
      steps = "steps"
      """

  @R-119.1
  Rule: The next id is the first feature of the map that has no feature folder yet, in build order

    Background:
      Given the input file product map contains:
        """
        # Product map

        | ID | Feature | Description | Depends on | Order |
        |---|---|---|---|---|
        | FEAT-001 | Sign in | A shopper signs in with their email. | - | 1 |
        | FEAT-002 | Orders | A signed-in shopper places an order. | FEAT-001 | 2 |
        """

    @EX-119.1.1
    Scenario: With nothing started, the first feature of the map comes next
      When alice runs next feature id
      Then the command succeeds
      And the stdout output contains:
        """
        FEAT-001  Sign in
        """

    @EX-119.1.2
    Scenario: A feature started out of order leaves the earlier one next
      When alice runs create feature with:
        | key | value    |
        | arg | FEAT-002 |
        | arg | --title  |
        | arg | Orders   |
      And alice runs next feature id
      Then the command succeeds
      And the stdout output contains:
        """
        FEAT-001  Sign in
        """

    @EX-119.1.3
    Scenario: When every feature of the map is started, a new id follows the highest and the output says why
      When alice runs create feature with:
        | key | value    |
        | arg | FEAT-001 |
        | arg | --title  |
        | arg | Sign in  |
      And alice runs create feature with:
        | key | value    |
        | arg | FEAT-002 |
        | arg | --title  |
        | arg | Orders   |
      And alice runs next feature id
      Then the command succeeds
      And the stdout output contains:
        """
        FEAT-003
        """
      And the stderr output contains:
        """
        every feature of the map is started
        """

    @EX-119.1.4
    Scenario: Work the map does not list, such as an adoption, is given an id above every map feature
      When alice runs next feature id with:
        | key | value         |
        | arg | --outside-map |
      Then the command succeeds
      And the stdout output contains:
        """
        FEAT-003
        """

  @R-119.2
  Rule: Starting a feature the map does not list warns the person and still creates it

    @EX-119.2.1
    Scenario: An id outside the map is created with a warning that names the way to add it
      Given the input file product map contains:
        """
        # Product map

        | ID | Feature | Description | Depends on | Order |
        |---|---|---|---|---|
        | FEAT-001 | Sign in | A shopper signs in with their email. | - | 1 |
        """
      When alice runs create feature with:
        | key | value    |
        | arg | FEAT-009 |
        | arg | --title  |
        | arg | Extra    |
      Then the command succeeds
      And the stderr output contains:
        """
        FEAT-009 is not in the feature map
        """
      And the stderr output contains:
        """
        /greenlight:change design
        """

  @R-119.3
  Rule: A project without a usable map gets plain ids, and a broken map never stops a command

    @EX-119.3.1
    Scenario: Without a map the next id follows the highest in use
      When alice runs next feature id
      Then the command succeeds
      And the stdout output contains:
        """
        FEAT-001
        """

    @EX-119.3.2
    Scenario: A malformed map is ignored with a warning
      Given the input file product map contains:
        """
        | ID | Feature |
        |---|---|
        | X1 | Oops |
        """
      When alice runs next feature id
      Then the command succeeds
      And the stdout output contains:
        """
        FEAT-001
        """
      And the stderr output contains:
        """
        the feature map is ignored
        """
