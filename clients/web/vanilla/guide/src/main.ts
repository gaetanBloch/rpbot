/**
 * RPBot Interactive Guide — Entry Point
 *
 * This guide embeds the vanilla web UI in an iframe and provides
 * an interactive tutorial overlay to help new users get started.
 */

import './styles/main.scss';
import { GuideApp } from './guide-app';

// Wait for DOM and iframe to be ready
document.addEventListener('DOMContentLoaded', () => {
  const iframe = document.getElementById('app-frame') as HTMLIFrameElement;

  iframe.addEventListener('load', () => {
    // Initialize the guide app once the vanilla app is loaded
    const app = new GuideApp();
    app.init();
  });
});
