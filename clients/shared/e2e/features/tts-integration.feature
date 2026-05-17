@tts-integration
Feature: Text-to-Speech Integration
  As a user
  I want to hear character voices
  So that I can have an immersive audio roleplay experience

  Background:
    Given the RPBot backend is running
    And the qwen3-tts Gradio server is running
    And the vanilla app is loaded
    And I have selected a character

  @tts-setup
  Scenario: TTS service is available
    Then the TTS service should be connected
    And the TTS status indicator should show "ready"

  @tts-playback
  Scenario: Play character response as audio
    Given I have received a response from the character
    When I click the play button on the assistant message
    Then I should hear the character's voice
    And the play button should change to a pause button

  @tts-playback
  Scenario: Pause audio playback
    Given audio is currently playing for a message
    When I click the pause button
    Then the audio should pause
    And the pause button should change to a play button

  @tts-playback
  Scenario: Stop audio playback
    Given audio is currently playing for a message
    When I click the stop button
    Then the audio should stop
    And playback should reset to the beginning

  @tts-autoplay
  Scenario: Enable autoplay for responses
    Given the settings panel is open
    When I enable the "Autoplay TTS" setting
    And I send a message
    Then the character response should automatically play audio

  @tts-autoplay
  Scenario: Disable autoplay
    Given autoplay is enabled
    And the settings panel is open
    When I disable the "Autoplay TTS" setting
    And I send a message
    Then the character response should not automatically play audio

  @tts-voice
  Scenario: Change character voice
    Given the settings panel is open
    When I open the voice settings for the current character
    And I select a different voice preset
    And I send a message
    Then the character should respond with the new voice

  @tts-voice-clone
  Scenario: Clone voice from audio sample
    Given the settings panel is open
    When I open the voice cloning dialog
    And I upload a voice sample audio file
    And I provide reference text
    And I click "Create Voice"
    Then the custom voice should be created
    And it should appear in the voice selection dropdown

  @tts-emotion
  Scenario: Set voice emotion/style
    Given the settings panel is open
    When I set the voice instruction to "Speak warmly and playfully"
    And I send a message
    Then the TTS should apply the emotion instruction

  @tts-model
  Scenario: Change TTS model size
    Given the settings panel is open
    When I select TTS model size "1.7B"
    And I send a message
    Then the TTS should use the selected model

  @tts-message-controls
  Scenario: Message bubble has TTS controls
    Given I have received a response from the character
    Then the assistant message bubble should have:
      | Control     | State    |
      | Play button | visible  |
      | Pause button| hidden   |
      | Stop button | visible  |
      | Progress bar| visible  |
