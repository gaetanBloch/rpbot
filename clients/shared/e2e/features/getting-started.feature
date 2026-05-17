@getting-started
Feature: Getting Started
  As a new user
  I want to send my first message to a character
  So that I can start roleplaying

  Background:
    Given the RPBot backend is running
    And the vanilla app is loaded

  @smoke
  Scenario: View available characters
    Then I should see the character list in the sidebar
    And the character list should not be empty

  @smoke
  Scenario: Select a character
    When I click on the first character in the list
    Then I should see the character's name in the chat area
    And the chat input should be enabled

  Scenario: Send first message and receive response
    Given I have selected a character
    When I type "Hello! Nice to meet you." in the chat input
    And I click the send button
    Then I should see my message in the chat
    And I should see a typing indicator
    And I should see a response from the character
    And the response should contain "[Echo]"

  Scenario: Character greeting is displayed
    Given I have selected a character with a first message
    Then I should see the character's greeting in the chat

  Scenario: Send message with Enter key
    Given I have selected a character
    When I type "Testing enter key" in the chat input
    And I press Enter
    Then I should see my message in the chat
    And I should see a response from the character
