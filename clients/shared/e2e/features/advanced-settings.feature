@advanced-settings
Feature: Advanced Settings
  As a power user
  I want to customize generation settings
  So that I can fine-tune the AI's responses

  Background:
    Given the RPBot backend is running
    And the vanilla app is loaded
    And I have selected a character

  @settings
  Scenario: Open and close settings panel
    When I click the settings toggle button
    Then the settings panel should be visible
    When I click the settings toggle button again
    Then the settings panel should be hidden

  @settings
  Scenario: Adjust temperature setting
    Given the settings panel is open
    When I set the temperature to 0.9
    And I send a message
    Then the request should use temperature 0.9

  @settings
  Scenario: Set max tokens
    Given the settings panel is open
    When I set max tokens to 512
    And I send a message
    Then the request should use max_tokens 512

  @settings
  Scenario: Change model selection
    Given multiple models are available
    When I select a different model from the dropdown
    And I send a message
    Then the request should use the selected model

  @lore
  Scenario: Enable lorebook
    Given lorebooks are available
    And the settings panel is open
    When I check a lorebook checkbox
    And I send a message containing a lore keyword
    Then the lore entries should be activated

  @lore
  Scenario: Force lore injection
    Given lorebooks are available
    And the settings panel is open
    When I check a lorebook checkbox
    And I check the "Force lore" option
    And I send a message
    Then all lore entries should be injected regardless of keywords

  @system-prompt
  Scenario: Select a system prompt
    Given system prompts are available
    And the settings panel is open
    When I select a system prompt from the dropdown
    And I send a message
    Then the system prompt should be included in the request

  @system-prompt
  Scenario: Create a new system prompt
    Given the settings panel is open
    When I enter content in the system prompt textarea
    And I click save
    And I enter a name for the prompt
    Then the system prompt should be saved
    And it should appear in the dropdown

  @system-prompt
  Scenario: Edit an existing system prompt
    Given the settings panel is open
    And I have selected a system prompt
    When I modify the content
    And I click save
    Then the system prompt should be updated

  @system-prompt
  Scenario: Delete a system prompt
    Given the settings panel is open
    And I have selected a system prompt
    When I click delete
    Then the system prompt should be removed from the dropdown
