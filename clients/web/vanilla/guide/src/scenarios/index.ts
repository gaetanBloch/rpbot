/**
 * Scenario registry — exports all available tutorial scenarios.
 */

export * from './types';
export { gettingStartedScenario } from './getting-started';
export { sessionManagementScenario } from './session-management';
export { advancedSettingsScenario } from './advanced-settings';
export { exportImportScenario } from './export-import';
export { ttsSetupScenario } from './tts-setup';
export { imagenSetupScenario } from './imagen-setup';

import type { Scenario } from './types';
import { gettingStartedScenario } from './getting-started';
import { sessionManagementScenario } from './session-management';
import { advancedSettingsScenario } from './advanced-settings';
import { exportImportScenario } from './export-import';
import { ttsSetupScenario } from './tts-setup';
import { imagenSetupScenario } from './imagen-setup';

/** All available scenarios in recommended order */
export const allScenarios: Scenario[] = [
  gettingStartedScenario,
  sessionManagementScenario,
  ttsSetupScenario,
  imagenSetupScenario,
  advancedSettingsScenario,
  exportImportScenario,
];

/** Get a scenario by ID */
export function getScenarioById(id: string): Scenario | undefined {
  return allScenarios.find((s) => s.id === id);
}
