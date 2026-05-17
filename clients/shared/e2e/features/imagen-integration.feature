@imagen-integration
Feature: Image Generation Integration
  As a user
  I want to generate images of scenes and characters
  So that I can visualize my roleplay experience

  Background:
    Given the RPBot backend is running
    And the ComfyUI server is running
    And the vanilla app is loaded
    And I have selected a character
    And I have an active conversation

  @imagen-setup
  Scenario: ComfyUI service is available
    Then the ImageGen service should be connected
    And the ImageGen status indicator should show "ready"

  @imagen-generate
  Scenario: Generate image from current scene
    When I click the "Generate Image" button
    And I select generation mode "Current Scene"
    Then I should see a loading indicator
    And an image should be generated based on the conversation
    And the image should appear in the chat

  @imagen-modes
  Scenario Outline: Generate image with different modes
    When I click the "Generate Image" button
    And I select generation mode "<mode>"
    Then the prompt should be built for "<mode>" context
    And the enhanced prompt should be sent to ComfyUI

    Examples:
      | mode              | context                              |
      | Scene Only        | Environment and setting description  |
      | Character Only    | Character appearance from card       |
      | User Only         | User persona appearance              |
      | Character + User  | Both characters in scene             |
      | Full Scene        | Complete scene with all elements     |

  @imagen-enhance
  Scenario: Prompt enhancement before generation
    When I click the "Generate Image" button
    And I select generation mode "Current Scene"
    Then the raw prompt should be enhanced by the LLM
    And the enhanced prompt should include:
      | Element           |
      | Composition       |
      | Lighting          |
      | Material textures |
      | Color scheme      |
      | Spatial depth     |

  @imagen-custom
  Scenario: Custom prompt for image generation
    When I click the "Generate Image" button
    And I enter a custom prompt "A moonlit garden with roses"
    And I click "Generate"
    Then the custom prompt should be enhanced
    And the image should be generated with the custom prompt

  @imagen-enhance-toggle
  Scenario: Disable prompt enhancement
    Given the settings panel is open
    When I disable "Auto-enhance prompts"
    And I generate an image with prompt "A simple cat"
    Then the prompt should be sent directly to ComfyUI without enhancement

  @imagen-workflow
  Scenario: Change ComfyUI workflow
    Given the settings panel is open
    When I select workflow "zimage-turbo-v2"
    And I generate an image
    Then the selected workflow should be used

  @imagen-inline
  Scenario: Image appears inline in chat
    When I generate an image
    Then the image should appear as a chat message
    And the image should be expandable on click
    And the image should show generation metadata on hover

  @imagen-regenerate
  Scenario: Regenerate image with same prompt
    Given I have generated an image
    When I click "Regenerate" on the image
    Then a new image should be generated with the same prompt
    And both images should be visible in the chat

  @imagen-seed
  Scenario: Lock seed for consistent generation
    Given the settings panel is open
    When I set a specific seed value "42"
    And I generate an image twice with the same prompt
    Then both images should be identical

  @imagen-queue
  Scenario: Image generation queue
    When I rapidly click "Generate Image" three times
    Then I should see a queue indicator
    And images should be generated one by one
    And queue status should update as each completes

  @imagen-cancel
  Scenario: Cancel pending generation
    Given I have started an image generation
    When I click "Cancel" on the pending generation
    Then the generation should be cancelled
    And I should see a cancellation message

  @imagen-character-appearance
  Scenario: Character appearance is included in generation
    Given the character card has appearance description
    When I generate an image with mode "Character Only"
    Then the character's appearance from the card should be in the prompt
    And the generated image should reflect the character's description

  @imagen-gallery
  Scenario: View generated images in gallery
    Given I have generated multiple images in the session
    When I click the "Image Gallery" button
    Then I should see all generated images
    And I should be able to download any image
    And I should be able to delete images from gallery
