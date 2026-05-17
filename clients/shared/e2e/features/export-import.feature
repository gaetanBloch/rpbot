@export-import
Feature: Export and Import Conversations
  As a user
  I want to export and import my conversations
  So that I can backup, share, or restore my chats

  Background:
    Given the RPBot backend is running
    And the vanilla app is loaded
    And I have selected a character

  @export
  Scenario: Export conversation as JSON
    Given I have an active session with multiple messages
    When I click the "Export JSON" button
    Then a JSON file should be downloaded
    And the file should contain the conversation messages
    And the file should contain the character information
    And the file should contain the session settings

  @export
  Scenario: Export conversation as Markdown
    Given I have an active session with multiple messages
    When I click the "Export MD" button
    Then a Markdown file should be downloaded
    And the file should contain formatted conversation
    And the file should include metadata headers

  @export
  Scenario: Export single message
    Given I have an active session with messages
    When I click the export button on a specific message
    Then a JSON file should be downloaded for that message
    And a Markdown file should be downloaded for that message

  @import
  Scenario: Import conversation from JSON
    Given I have a valid RPBot export JSON file
    When I click the "Import" button
    And I select the JSON file
    Then the conversation should be loaded
    And I should see the imported messages in the chat

  @import
  Scenario: Import replaces current conversation
    Given I have an active session with messages
    And I have a valid RPBot export JSON file
    When I import the JSON file
    Then the chat should show only the imported messages
    And the previous messages should be replaced

  @import
  Scenario: Invalid import file shows error
    Given I have an invalid JSON file
    When I try to import the file
    Then I should see an error message
    And the current conversation should remain unchanged

  @import
  Scenario: Import single message appends to conversation
    Given I have an active session with messages
    And I have a single-message export file
    When I import the single-message file
    Then the message should be appended to the conversation

  @export
  Scenario: Export buttons are disabled with no messages
    Given I have selected a character but no messages
    Then the export buttons should be disabled
