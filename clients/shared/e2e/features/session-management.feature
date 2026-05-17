@session-management
Feature: Session Management
  As a returning user
  I want to manage my conversation sessions
  So that I can continue or restart conversations

  Background:
    Given the RPBot backend is running
    And the vanilla app is loaded
    And I have selected a character

  Scenario: Session is created after first message
    When I send a message "Starting a new conversation"
    Then I should see a session ID in the status bar
    And the session should appear in the sessions list

  Scenario: Session persists conversation history
    Given I have an active session with messages
    When I refresh the page
    And I select the same character
    Then I should see my previous messages in the chat

  Scenario: Start a new chat clears messages
    Given I have an active session with messages
    When I click the "New Chat" button
    Then the chat should be cleared
    And the session ID should be reset

  Scenario: Reset session deletes server-side history
    Given I have an active session with messages
    When I click the "Reset Session" button
    Then the chat should be cleared
    And the session should be deleted from the server

  Scenario: Switch between sessions
    Given I have multiple sessions for different characters
    When I click on a different session in the sidebar
    Then the chat should load that session's messages
    And the character should switch accordingly

  Scenario: Delete a session
    Given I have an active session
    When I click the delete button on the session
    Then the session should be removed from the list
    And the chat should be cleared if it was the active session
