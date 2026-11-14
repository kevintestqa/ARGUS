
Feature: ECS target configuration validation
  As an infrastructure engineer
  I want ARGUS to validate ECS target configurations
  So that assessments only run against valid targets

  Scenario: Accept a valid ECS target configuration
    Given an ECS target with valid region, cluster, and service identifiers
    When ARGUS validates the target configuration
    Then the configuration should be accepted

  Scenario: Reject a target configuration missing the ECS cluster
    Given an ECS target without a cluster identifier
    When ARGUS attempts to validate the invalid target configuration
    Then the configuration should be rejected
    And the missing cluster should be reported as a required-field error

  Scenario Outline: Reject whitespace-only target identifiers
    Given an ECS target whose <field> identifier contains only whitespace
    When ARGUS attempts to validate the invalid target configuration
    Then the configuration should be rejected
    And the validation error should identify the <field>

    Examples:
      | field   |
      | region  |
      | cluster |
      | service |
  
  Scenario Outline: Reject identifiers with surrounding whitespace
    Given an ECS target whose <field> identifier has <position> whitespace
    When ARGUS attempts to validate the invalid target configuration
    Then the configuration should be rejected
    And the validation error should identify the <field>

    Examples:
    | field   | position |
    | region  | leading  |
    | region  | trailing |
    | cluster | leading  |
    | cluster | trailing |
    | service | leading  |
    |  service | trailing |