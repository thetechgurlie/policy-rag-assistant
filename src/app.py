import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlparse

from generate import ask

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PORT = 5000

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Zen • Zyntra AI</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap" rel="stylesheet">
  <style>
    * {
      box-sizing: border-box;
      margin: 0;
      padding: 0;
      font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
      transition: background-color 0.3s ease, border-color 0.3s ease, color 0.3s ease;
    }

    /* =========================================================================
       THEME 1: LAVENDER PASTEL (Default)
       ========================================================================= */
    body {
      min-height: 100vh;
      background: linear-gradient(135deg, #e4ebfb 0%, #ecdcf8 40%, #fbe9f2 100%);
      color: #1e1b4b;
      display: flex;
      justify-content: center;
      align-items: center;
      padding: 16px;
      overflow-x: hidden;
      position: relative;
    }

    .orb-ambient {
      position: absolute;
      border-radius: 50%;
      filter: blur(85px);
      z-index: 0;
      pointer-events: none;
      opacity: 0.6;
      animation: float 14s ease-in-out infinite alternate;
    }
    .orb-ambient-1 {
      width: 450px;
      height: 450px;
      background: radial-gradient(circle, #a78bfa 0%, rgba(192, 132, 252, 0) 70%);
      top: -100px;
      left: -100px;
    }
    .orb-ambient-2 {
      width: 480px;
      height: 480px;
      background: radial-gradient(circle, #f472b6 0%, rgba(244, 114, 182, 0) 70%);
      bottom: -120px;
      right: -80px;
      animation-duration: 18s;
    }
    .orb-ambient-3 {
      width: 360px;
      height: 360px;
      background: radial-gradient(circle, #93c5fd 0%, rgba(147, 197, 253, 0) 70%);
      top: 40%;
      right: 15%;
      animation-duration: 16s;
    }

    @keyframes float {
      0% { transform: translateY(0) scale(1); }
      100% { transform: translateY(-35px) scale(1.06); }
    }

    /* Main Container Card */
    .app-card {
      width: 100%;
      max-width: 620px;
      height: 92vh;
      max-height: 860px;
      background: rgba(255, 255, 255, 0.7);
      backdrop-filter: blur(30px);
      -webkit-backdrop-filter: blur(30px);
      border: 1px solid rgba(255, 255, 255, 0.9);
      border-radius: 34px;
      box-shadow: 0 24px 60px -12px rgba(99, 102, 241, 0.18),
                  0 0 0 1px rgba(255, 255, 255, 0.5) inset;
      display: flex;
      flex-direction: column;
      position: relative;
      z-index: 10;
      overflow: hidden;
    }

    /* Header */
    .app-header {
      padding: 16px 24px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      border-bottom: 1px solid rgba(226, 232, 240, 0.6);
      background: rgba(255, 255, 255, 0.4);
      flex-shrink: 0;
    }
    .brand-title {
      font-size: 16px;
      font-weight: 800;
      letter-spacing: 0.5px;
      color: #6d28d9;
      display: flex;
      align-items: center;
      gap: 6px;
    }
    .header-actions {
      display: flex;
      align-items: center;
      gap: 8px;
    }
    .icon-btn {
      background: rgba(255, 255, 255, 0.6);
      border: 1px solid rgba(203, 213, 225, 0.8);
      color: #475569;
      font-size: 14px;
      width: 34px;
      height: 34px;
      border-radius: 12px;
      display: flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
      transition: all 0.2s ease;
    }
    .icon-btn:hover {
      background: #ffffff;
      transform: scale(1.06);
      box-shadow: 0 4px 10px rgba(0, 0, 0, 0.06);
    }
    .clear-btn {
      background: transparent;
      border: 1px solid rgba(203, 213, 225, 0.7);
      color: #64748b;
      font-size: 11.5px;
      font-weight: 600;
      padding: 6px 12px;
      border-radius: 12px;
      cursor: pointer;
      transition: all 0.2s ease;
    }
    .clear-btn:hover {
      background: rgba(239, 68, 68, 0.08);
      border-color: #fca5a5;
      color: #ef4444;
    }

    /* Scrollable Middle Container */
    .chat-scroll-area {
      flex: 1 1 auto;
      min-height: 0;
      overflow-y: auto;
      padding: 20px 22px;
      display: flex;
      flex-direction: column;
    }
    .chat-scroll-area::-webkit-scrollbar {
      width: 5px;
    }
    .chat-scroll-area::-webkit-scrollbar-thumb {
      background: rgba(148, 163, 184, 0.3);
      border-radius: 10px;
    }

    /* Hero / Welcome View */
    .hero-view {
      display: flex;
      flex-direction: column;
      align-items: center;
      text-align: center;
      padding: 18px 10px 10px;
      margin: auto 0;
      transition: all 0.3s ease;
    }
    .hero-view.hidden {
      display: none;
    }

    /* Zen AI Orb */
    .zen-orb {
      width: 115px;
      height: 115px;
      border-radius: 50%;
      background: radial-gradient(circle at 35% 35%, #d8b4fe 0%, #a855f7 45%, #6366f1 100%);
      box-shadow: 0 0 45px rgba(168, 85, 247, 0.6),
                  0 0 80px rgba(192, 132, 252, 0.35);
      display: flex;
      align-items: center;
      justify-content: center;
      margin-bottom: 20px;
      animation: pulse-zen 4s ease-in-out infinite;
    }
    .zen-eyes {
      display: flex;
      gap: 14px;
    }
    .zen-eye {
      width: 10px;
      height: 18px;
      background: #ffffff;
      border-radius: 6px;
      box-shadow: 0 0 10px rgba(255, 255, 255, 0.95);
      animation: blink 4.5s infinite;
    }

    @keyframes pulse-zen {
      0%, 100% {
        transform: scale(1);
        box-shadow: 0 0 45px rgba(168, 85, 247, 0.6), 0 0 80px rgba(192, 132, 252, 0.35);
      }
      50% {
        transform: scale(1.05);
        box-shadow: 0 0 65px rgba(168, 85, 247, 0.8), 0 0 100px rgba(192, 132, 252, 0.5);
      }
    }
    @keyframes blink {
      0%, 95%, 100% { transform: scaleY(1); }
      97.5% { transform: scaleY(0.1); }
    }

    .zen-title {
      font-size: 24px;
      font-weight: 800;
      color: #1e1b4b;
      margin-bottom: 8px;
    }
    .zen-subtitle {
      font-size: 14px;
      line-height: 1.5;
      color: #64748b;
      margin-bottom: 22px;
      max-width: 420px;
    }

    /* Suggestions Grid */
    .suggestions-grid {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 10px;
      width: 100%;
      max-width: 480px;
    }
    .suggestion-btn {
      background: rgba(255, 255, 255, 0.85);
      border: 1px solid rgba(226, 232, 240, 0.9);
      border-radius: 16px;
      padding: 12px 14px;
      font-size: 13px;
      font-weight: 600;
      color: #4338ca;
      text-align: left;
      cursor: pointer;
      display: flex;
      align-items: center;
      gap: 8px;
      transition: all 0.2s ease;
      box-shadow: 0 2px 6px rgba(99, 102, 241, 0.04);
    }
    .suggestion-btn:hover {
      background: #ffffff;
      transform: translateY(-2px);
      box-shadow: 0 6px 16px rgba(124, 58, 237, 0.12);
      border-color: #c4b5fd;
    }

    /* Chat Messages */
    .chat-messages {
      display: flex;
      flex-direction: column;
      gap: 16px;
      width: 100%;
    }
    .msg-row {
      display: flex;
      flex-direction: column;
      animation: fadeIn 0.25s ease;
    }
    @keyframes fadeIn {
      from { opacity: 0; transform: translateY(6px); }
      to { opacity: 1; transform: translateY(0); }
    }
    .msg-row.user {
      align-items: flex-end;
    }
    .msg-row.assistant {
      align-items: flex-start;
    }

    .bubble {
      max-width: 85%;
      padding: 12px 16px;
      border-radius: 20px;
      font-size: 14px;
      line-height: 1.55;
    }
    .msg-row.user .bubble {
      background: linear-gradient(135deg, #7c3aed 0%, #6366f1 100%);
      color: #ffffff;
      border-bottom-right-radius: 6px;
      box-shadow: 0 5px 15px rgba(99, 102, 241, 0.22);
    }
    .msg-row.assistant .bubble {
      background: rgba(255, 255, 255, 0.95);
      color: #1e1b4b;
      border-bottom-left-radius: 6px;
      border: 1px solid rgba(226, 232, 240, 0.85);
      box-shadow: 0 3px 12px rgba(0, 0, 0, 0.04);
      white-space: pre-wrap;
    }

    /* Subtle Micro-Sources */
    .sources-tray {
      margin-top: 6px;
      display: flex;
      flex-wrap: wrap;
      gap: 5px;
      align-items: center;
      padding-left: 2px;
    }
    .source-label {
      font-size: 10px;
      font-weight: 700;
      color: #94a3b8;
      text-transform: uppercase;
      letter-spacing: 0.5px;
    }
    .source-pill {
      background: rgba(124, 58, 237, 0.06);
      border: 1px solid rgba(124, 58, 237, 0.14);
      color: #7c3aed;
      font-size: 11px;
      font-weight: 600;
      padding: 2px 8px;
      border-radius: 8px;
      display: inline-flex;
      align-items: center;
      gap: 4px;
      cursor: pointer;
      transition: all 0.15s ease;
    }
    .source-pill:hover {
      background: rgba(124, 58, 237, 0.12);
      transform: translateY(-1px);
    }

    /* Loading Bubble */
    .loading-bubble {
      display: inline-flex;
      align-items: center;
      gap: 5px;
      padding: 12px 18px;
    }
    .loading-dot {
      width: 6px;
      height: 6px;
      background: #8b5cf6;
      border-radius: 50%;
      animation: pulse-dot 1.4s infinite ease-in-out both;
    }
    .loading-dot:nth-child(1) { animation-delay: -0.32s; }
    .loading-dot:nth-child(2) { animation-delay: -0.16s; }
    @keyframes pulse-dot {
      0%, 80%, 100% { transform: scale(0); opacity: 0.4; }
      40% { transform: scale(1); opacity: 1; }
    }

    /* Bottom Input Section */
    .input-section {
      flex-shrink: 0;
      padding: 14px 20px 18px;
      background: rgba(255, 255, 255, 0.7);
      border-top: 1px solid rgba(226, 232, 240, 0.7);
    }
    .input-capsule {
      display: flex;
      align-items: center;
      background: #ffffff;
      border: 1.5px solid rgba(203, 213, 225, 0.9);
      border-radius: 30px;
      padding: 5px 6px 5px 18px;
      box-shadow: 0 4px 16px rgba(99, 102, 241, 0.08);
      transition: all 0.2s ease;
    }
    .input-capsule:focus-within {
      border-color: #8b5cf6;
      box-shadow: 0 0 0 3px rgba(139, 92, 246, 0.2), 0 6px 20px rgba(99, 102, 241, 0.12);
    }
    .chat-input {
      flex: 1;
      border: none;
      outline: none;
      font-size: 14.5px;
      color: #1e1b4b;
      background: transparent;
      padding: 6px 0;
    }
    .chat-input::placeholder {
      color: #94a3b8;
    }
    .send-btn {
      width: 40px;
      height: 40px;
      border-radius: 50%;
      background: linear-gradient(135deg, #7c3aed 0%, #6366f1 100%);
      color: #ffffff;
      border: none;
      cursor: pointer;
      display: flex;
      align-items: center;
      justify-content: center;
      transition: all 0.2s ease;
      box-shadow: 0 3px 10px rgba(124, 58, 237, 0.28);
      flex-shrink: 0;
    }
    .send-btn:hover:not(:disabled) {
      transform: scale(1.05);
      box-shadow: 0 5px 14px rgba(124, 58, 237, 0.4);
    }
    .send-btn:disabled {
      opacity: 0.5;
      cursor: not-allowed;
    }

    /* Modal for Document Preview */
    .modal-overlay {
      position: fixed;
      inset: 0;
      background: rgba(15, 23, 42, 0.45);
      backdrop-filter: blur(8px);
      display: none;
      align-items: center;
      justify-content: center;
      z-index: 100;
      padding: 20px;
    }
    .modal-overlay.open {
      display: flex;
    }
    .modal-box {
      width: 100%;
      max-width: 540px;
      max-height: 80vh;
      background: #ffffff;
      border-radius: 24px;
      padding: 22px;
      box-shadow: 0 25px 50px rgba(0, 0, 0, 0.25);
      display: flex;
      flex-direction: column;
      gap: 14px;
      animation: modalPop 0.2s ease;
    }
    @keyframes modalPop {
      from { transform: scale(0.95); opacity: 0; }
      to { transform: scale(1); opacity: 1; }
    }
    .modal-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      border-bottom: 1px solid #f1f5f9;
      padding-bottom: 10px;
    }
    .modal-title {
      font-size: 15px;
      font-weight: 700;
      color: #1e1b4b;
    }
    .modal-close {
      background: transparent;
      border: none;
      font-size: 22px;
      color: #64748b;
      cursor: pointer;
    }
    .modal-body {
      font-size: 13.5px;
      line-height: 1.6;
      color: #334155;
      overflow-y: auto;
      white-space: pre-wrap;
      background: #f8fafc;
      padding: 16px;
      border-radius: 14px;
      border: 1px solid #e2e8f0;
    }

    /* =========================================================================
       THEME 2: DARK CYBER/MIDNIGHT MODE (🌙)
       ========================================================================= */
    body.theme-dark {
      background: linear-gradient(135deg, #090d16 0%, #111827 50%, #0f172a 100%);
      color: #f1f5f9;
    }
    body.theme-dark .orb-ambient-1 {
      background: radial-gradient(circle, #7c3aed 0%, rgba(124, 58, 237, 0) 70%);
      opacity: 0.35;
    }
    body.theme-dark .orb-ambient-2 {
      background: radial-gradient(circle, #ec4899 0%, rgba(236, 72, 153, 0) 70%);
      opacity: 0.25;
    }
    body.theme-dark .orb-ambient-3 {
      background: radial-gradient(circle, #38bdf8 0%, rgba(56, 189, 248, 0) 70%);
      opacity: 0.3;
    }
    body.theme-dark .app-card {
      background: rgba(17, 24, 39, 0.75);
      border: 1px solid rgba(255, 255, 255, 0.1);
      box-shadow: 0 24px 60px -12px rgba(0, 0, 0, 0.6), 0 0 0 1px rgba(255, 255, 255, 0.05) inset;
    }
    body.theme-dark .app-header {
      background: rgba(15, 23, 42, 0.6);
      border-bottom: 1px solid rgba(255, 255, 255, 0.08);
    }
    body.theme-dark .brand-title {
      color: #c084fc;
    }
    body.theme-dark .icon-btn {
      background: rgba(30, 41, 59, 0.8);
      border-color: rgba(255, 255, 255, 0.12);
      color: #e2e8f0;
    }
    body.theme-dark .clear-btn {
      border-color: rgba(255, 255, 255, 0.15);
      color: #94a3b8;
    }
    body.theme-dark .zen-title {
      color: #f8fafc;
    }
    body.theme-dark .zen-subtitle {
      color: #94a3b8;
    }
    body.theme-dark .suggestion-btn {
      background: rgba(30, 41, 59, 0.85);
      border-color: rgba(255, 255, 255, 0.08);
      color: #c084fc;
    }
    body.theme-dark .suggestion-btn:hover {
      background: #1e293b;
      border-color: #a855f7;
      box-shadow: 0 6px 16px rgba(168, 85, 247, 0.25);
    }
    body.theme-dark .msg-row.assistant .bubble {
      background: rgba(30, 41, 59, 0.9);
      border-color: rgba(255, 255, 255, 0.08);
      color: #f1f5f9;
    }
    body.theme-dark .source-pill {
      background: rgba(168, 85, 247, 0.15);
      border-color: rgba(168, 85, 247, 0.3);
      color: #d8b4fe;
    }
    body.theme-dark .input-section {
      background: rgba(15, 23, 42, 0.65);
      border-top: 1px solid rgba(255, 255, 255, 0.08);
    }
    body.theme-dark .input-capsule {
      background: #1e293b;
      border-color: rgba(255, 255, 255, 0.12);
    }
    body.theme-dark .chat-input {
      color: #f8fafc;
    }
    body.theme-dark .chat-input::placeholder {
      color: #64748b;
    }
    body.theme-dark .modal-box {
      background: #1e293b;
      color: #f1f5f9;
    }
    body.theme-dark .modal-header {
      border-bottom-color: rgba(255, 255, 255, 0.08);
    }
    body.theme-dark .modal-title {
      color: #f8fafc;
    }
    body.theme-dark .modal-body {
      background: #0f172a;
      border-color: rgba(255, 255, 255, 0.08);
      color: #cbd5e1;
    }

    /* =========================================================================
       THEME 3: PALE WARM YELLOW / COZY SOLAR (☀️)
       ========================================================================= */
    body.theme-yellow {
      background: linear-gradient(135deg, #fefce8 0%, #fef3c7 45%, #fffbeb 100%);
      color: #451a03;
    }
    body.theme-yellow .orb-ambient-1 {
      background: radial-gradient(circle, #fde047 0%, rgba(253, 224, 71, 0) 70%);
      opacity: 0.55;
    }
    body.theme-yellow .orb-ambient-2 {
      background: radial-gradient(circle, #fb923c 0%, rgba(251, 146, 60, 0) 70%);
      opacity: 0.45;
    }
    body.theme-yellow .orb-ambient-3 {
      background: radial-gradient(circle, #fed7aa 0%, rgba(254, 215, 170, 0) 70%);
      opacity: 0.5;
    }
    body.theme-yellow .app-card {
      background: rgba(255, 255, 255, 0.85);
      border: 1px solid rgba(251, 191, 36, 0.35);
      box-shadow: 0 24px 60px -12px rgba(217, 119, 6, 0.15), 0 0 0 1px rgba(255, 255, 255, 0.6) inset;
    }
    body.theme-yellow .app-header {
      background: rgba(255, 251, 235, 0.7);
      border-bottom: 1px solid rgba(251, 191, 36, 0.25);
    }
    body.theme-yellow .brand-title {
      color: #b45309;
    }
    body.theme-yellow .icon-btn {
      background: rgba(255, 251, 235, 0.9);
      border-color: rgba(251, 191, 36, 0.4);
      color: #92400e;
    }
    body.theme-yellow .clear-btn {
      border-color: rgba(251, 191, 36, 0.35);
      color: #92400e;
    }
    body.theme-yellow .zen-orb {
      background: radial-gradient(circle at 35% 35%, #fef08a 0%, #f59e0b 50%, #d97706 100%);
      box-shadow: 0 0 45px rgba(245, 158, 11, 0.55), 0 0 80px rgba(251, 191, 36, 0.35);
    }
    body.theme-yellow .zen-title {
      color: #78350f;
    }
    body.theme-yellow .zen-subtitle {
      color: #92400e;
    }
    body.theme-yellow .suggestion-btn {
      background: rgba(255, 255, 255, 0.95);
      border-color: rgba(251, 191, 36, 0.35);
      color: #b45309;
    }
    body.theme-yellow .suggestion-btn:hover {
      background: #ffffff;
      border-color: #f59e0b;
      box-shadow: 0 6px 16px rgba(245, 158, 11, 0.15);
    }
    body.theme-yellow .msg-row.user .bubble {
      background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%);
      box-shadow: 0 5px 15px rgba(217, 119, 6, 0.25);
    }
    body.theme-yellow .msg-row.assistant .bubble {
      background: rgba(255, 255, 255, 0.95);
      border-color: rgba(251, 191, 36, 0.25);
      color: #451a03;
    }
    body.theme-yellow .source-pill {
      background: rgba(245, 158, 11, 0.08);
      border-color: rgba(245, 158, 11, 0.25);
      color: #b45309;
    }
    body.theme-yellow .input-section {
      background: rgba(255, 251, 235, 0.75);
      border-top: 1px solid rgba(251, 191, 36, 0.25);
    }
    body.theme-yellow .input-capsule {
      background: #ffffff;
      border-color: rgba(245, 158, 11, 0.4);
    }
    body.theme-yellow .chat-input {
      color: #451a03;
    }
    body.theme-yellow .send-btn {
      background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%);
      box-shadow: 0 3px 10px rgba(217, 119, 6, 0.3);
    }
  </style>
</head>
<body>
  <div class="orb-ambient orb-ambient-1"></div>
  <div class="orb-ambient orb-ambient-2"></div>
  <div class="orb-ambient orb-ambient-3"></div>

  <div class="app-card">
    <!-- Header with Theme Switcher & Reset -->
    <div class="app-header">
      <div class="brand-title">
        <span>✨</span> Zen
      </div>
      <div class="header-actions">
        <!-- 3-Way Theme Switcher Icon -->
        <button class="icon-btn" id="themeBtn" onclick="cycleTheme()" title="Switch Theme (Lavender / Dark / Pale Yellow)">
          🌙
        </button>
        <button class="clear-btn" onclick="clearChat()">Reset Chat</button>
      </div>
    </div>

    <!-- Scrollable Middle Section -->
    <div class="chat-scroll-area" id="scrollArea">
      <!-- Welcome Hero -->
      <div class="hero-view" id="heroView">
        <div class="zen-orb">
          <div class="zen-eyes">
            <div class="zen-eye"></div>
            <div class="zen-eye"></div>
          </div>
        </div>
        <h1 class="zen-title">Hey! I'm Zen ✨</h1>
        <p class="zen-subtitle">Tell me what's on your mind. Policies, leave days, hybrid vibe, or who runs what — I got you.</p>

        <div class="suggestions-grid">
          <button class="suggestion-btn" onclick="sendPrompt('What is zyntra\\'s leave policy?')">
            <span>🏖️</span> Leave & Wellness Days
          </button>
          <button class="suggestion-btn" onclick="sendPrompt('What is the work from home policy?')">
            <span>🏡</span> Hybrid & Remote Rules
          </button>
          <button class="suggestion-btn" onclick="sendPrompt('Who is the owner and CTO of Zyntra?')">
            <span>👥</span> Leadership & Execs
          </button>
          <button class="suggestion-btn" onclick="sendPrompt('What are the company\\'s security practices?')">
            <span>🛡️</span> Security & Data Rules
          </button>
        </div>
      </div>

      <!-- Messages Stream -->
      <div class="chat-messages" id="chatMessages"></div>
    </div>

    <!-- Bottom Input Section -->
    <div class="input-section">
      <div class="input-capsule">
        <input 
          type="text" 
          id="userInput" 
          class="chat-input" 
          placeholder="Ask me anything about Zyntra..." 
          autocomplete="off"
        />
        <button id="sendBtn" class="send-btn" onclick="handleSend()">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round">
            <line x1="22" y1="2" x2="11" y2="13"></line>
            <polygon points="22 2 15 22 11 13 2 9 22 2"></polygon>
          </svg>
        </button>
      </div>
    </div>
  </div>

  <!-- Document Chunk Preview Modal -->
  <div class="modal-overlay" id="modalOverlay" onclick="closeModal(event)">
    <div class="modal-box" onclick="event.stopPropagation()">
      <div class="modal-header">
        <div class="modal-title" id="modalTitle">📄 Document Source</div>
        <button class="modal-close" onclick="closeModal()">&times;</button>
      </div>
      <div class="modal-body" id="modalBody"></div>
    </div>
  </div>

  <script>
    const scrollArea = document.getElementById('scrollArea');
    const heroView = document.getElementById('heroView');
    const chatMessages = document.getElementById('chatMessages');
    const userInput = document.getElementById('userInput');
    const sendBtn = document.getElementById('sendBtn');
    const themeBtn = document.getElementById('themeBtn');
    let chunkRegistry = {};

    // ------------------------------------------------------------------------
    // 3-WAY THEME SWITCHER (Lavender -> Dark -> Pale Yellow)
    // ------------------------------------------------------------------------
    const themes = ['lavender', 'dark', 'yellow'];
    const themeIcons = {
      lavender: '🌙', // clicking goes to dark
      dark: '☀️',     // clicking goes to yellow
      yellow: '🔮'    // clicking goes to lavender
    };

    let currentTheme = localStorage.getItem('zen_theme') || 'lavender';
    applyTheme(currentTheme);

    function cycleTheme() {
      const nextIndex = (themes.indexOf(currentTheme) + 1) % themes.length;
      currentTheme = themes[nextIndex];
      localStorage.setItem('zen_theme', currentTheme);
      applyTheme(currentTheme);
    }

    function applyTheme(theme) {
      document.body.className = '';
      if (theme !== 'lavender') {
        document.body.classList.add('theme-' + theme);
      }
      themeBtn.innerText = themeIcons[theme] || '🌙';
    }

    // Friendly display names for documents
    function formatDocName(raw) {
      if (raw.includes('Overview')) return 'Company Overview';
      if (raw.includes('Policy')) return 'Work Policy';
      if (raw.includes('Handbook')) return 'Engineering Handbook';
      return raw.replace('.docx', '');
    }

    userInput.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        handleSend();
      }
    });

    function sendPrompt(text) {
      userInput.value = text;
      handleSend();
    }

    function clearChat() {
      chatMessages.innerHTML = '';
      heroView.classList.remove('hidden');
      chunkRegistry = {};
    }

    async function handleSend() {
      const query = userInput.value.trim();
      if (!query) return;

      if (heroView) {
        heroView.classList.add('hidden');
      }

      appendMessage('user', query);
      userInput.value = '';
      sendBtn.disabled = true;

      const loadingId = appendLoading();

      try {
        const res = await fetch('/api/chat', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ question: query })
        });
        const data = await res.json();
        removeLoading(loadingId);

        appendMessage('assistant', data.answer, data.sources, data.chunks);
      } catch (err) {
        removeLoading(loadingId);
        appendMessage('assistant', "Uh oh, couldn't reach Zen right now. Check if the server is running!");
      } finally {
        sendBtn.disabled = false;
        userInput.focus();
      }
    }

    function appendMessage(role, text, sources = [], chunks = []) {
      const row = document.createElement('div');
      row.className = `msg-row ${role}`;

      const bubble = document.createElement('div');
      bubble.className = 'bubble';
      bubble.innerText = text;
      row.appendChild(bubble);

      // Only show sources if sources are present (suppressed for conversation history answers)
      if (role === 'assistant' && sources && sources.length > 0) {
        const tray = document.createElement('div');
        tray.className = 'sources-tray';
        
        const label = document.createElement('span');
        label.className = 'source-label';
        label.innerText = 'Source:';
        tray.appendChild(label);

        sources.forEach((src) => {
          const pill = document.createElement('span');
          pill.className = 'source-pill';
          pill.innerHTML = `📄 ${formatDocName(src)}`;
          
          const relatedChunks = (chunks || []).filter(c => c.source === src);
          const chunkId = 'chunk_' + Math.random().toString(36).substring(2, 9);
          chunkRegistry[chunkId] = {
            source: formatDocName(src) + ' (' + src + ')',
            text: relatedChunks.map(c => `[Chunk ID: ${c.chunk_id}]\n` + c.text).join('\\n\\n---\\n\\n') || 'Content referenced from ' + src
          };

          pill.onclick = () => openModal(chunkId);
          tray.appendChild(pill);
        });

        row.appendChild(tray);
      }

      chatMessages.appendChild(row);
      scrollArea.scrollTop = scrollArea.scrollHeight;
    }

    function appendLoading() {
      const id = 'loading_' + Date.now();
      const row = document.createElement('div');
      row.className = 'msg-row assistant';
      row.id = id;

      const bubble = document.createElement('div');
      bubble.className = 'bubble loading-bubble';
      bubble.innerHTML = `
        <div class="loading-dot"></div>
        <div class="loading-dot"></div>
        <div class="loading-dot"></div>
      `;
      row.appendChild(bubble);
      chatMessages.appendChild(row);
      scrollArea.scrollTop = scrollArea.scrollHeight;
      return id;
    }

    function removeLoading(id) {
      const el = document.getElementById(id);
      if (el) el.remove();
    }

    function openModal(chunkId) {
      const data = chunkRegistry[chunkId];
      if (!data) return;
      document.getElementById('modalTitle').innerText = '📄 ' + data.source;
      document.getElementById('modalBody').innerText = data.text;
      document.getElementById('modalOverlay').classList.add('open');
    }

    function closeModal() {
      document.getElementById('modalOverlay').classList.remove('open');
    }
  </script>
</body>
</html>
"""


class RequestHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlparse(self.path)
        if url.path in ["/", "/index.html"]:
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(HTML_TEMPLATE.encode("utf-8"))
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        url = urlparse(self.path)
        if url.path == "/api/chat":
            content_length = int(self.headers.get("Content-Length", 0))
            post_body = self.rfile.read(content_length)
            try:
                data = json.loads(post_body.decode("utf-8"))
                question = data.get("question", "").strip()

                if not question:
                    res = {"answer": "Ask me anything!", "sources": [], "chunks": []}
                else:
                    res = ask(question, return_dict=True)

                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(json.dumps(res).encode("utf-8"))

            except Exception as e:
                self.send_response(500)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.end_headers()
                self.wfile.write(json.dumps({"error": str(e)}).encode("utf-8"))
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        print(f"[{self.log_date_time_string()}] {format % args}")


if __name__ == "__main__":
    server = HTTPServer(("127.0.0.1", PORT), RequestHandler)
    print("=" * 65)
    print(f" ✨ Zen AI Web UI is running at: http://localhost:{PORT}")
    print(" Press Ctrl + C to stop the server.")
    print("=" * 65)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping server...")
        server.server_close()
