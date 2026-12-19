/**
 * AI CodeReview Pro – main.js
 * Comprehensive Controller for:
 * 1. Restored Clean UI & Real-Time Multi-Language Detection (10 Languages)
 * 2. 100-Point Transparent Rubric Review Engine
 * 3. Automatic Error Correction & Diff Viewer (Fix This Error, Fix All, Undo)
 * 4. Multi-Language Isolated Sandbox Execution & Compiler Registry
 * 5. Gemini AI Assistant Chat (Monaco/Editor Context, Abort, History, Health)
 */

'use strict';

/* ================================================================
   APPLICATION STATE
   ================================================================ */
const state = {
  activeLanguage: 'Python',
  detectedLanguage: 'Python',
  isMismatch: false,
  isSendingChat: false,
  originalCode: '',
  fixedCode: '',
  lastFindings: [],
  chatHistory: [],
  lastSessionId: null,
  activeFileName: null,
  chatAbortController: null,
  lastUserMessage: '',
  chatUserScrolledUp: false,

  // Dedicated Independent Analysis Subsystem State
  analysis: {
    analysisLoading: false,
    analysisResult: null,
    analysisError: null,
    analysisRequestId: null,
    analysisVersion: 0
  },

  // Dedicated Independent Execution Subsystem State
  execution: {
    executionLoading: false,
    executionStatus: 'Ready',
    executionOutput: '',
    executionError: null,
    executionId: null,
    executionOffset: 0,
    executionPollTimer: null,
    executionRunCount: 0,
    executionPollErrorCount: 0,
    executionUserScrolledUp: false,
    executionActiveTab: 'output'
  },

  // Backward-compatible accessors
  get isAnalyzing() { return this.analysis.analysisLoading; },
  set isAnalyzing(v) { this.analysis.analysisLoading = !!v; },
  get activeAnalysisId() { return this.analysis.analysisRequestId; },
  set activeAnalysisId(v) { this.analysis.analysisRequestId = v; },
  get analysisVersion() { return this.analysis.analysisVersion; },
  set analysisVersion(v) { this.analysis.analysisVersion = v; },

  get isTerminalRunning() { return this.execution.executionLoading; },
  set isTerminalRunning(v) { this.execution.executionLoading = !!v; },
  get isExecuting() { return this.execution.executionLoading; },
  set isExecuting(v) { this.execution.executionLoading = !!v; },
  get activeTerminalExecutionId() { return this.execution.executionId; },
  set activeTerminalExecutionId(v) { this.execution.executionId = v; },
  get terminalOffset() { return this.execution.executionOffset; },
  set terminalOffset(v) { this.execution.executionOffset = v; },
  get terminalPollTimer() { return this.execution.executionPollTimer; },
  set terminalPollTimer(v) { this.execution.executionPollTimer = v; },
  get terminalRunCount() { return this.execution.executionRunCount; },
  set terminalRunCount(v) { this.execution.executionRunCount = v; },
  get terminalPollErrorCount() { return this.execution.executionPollErrorCount; },
  set terminalPollErrorCount(v) { this.execution.executionPollErrorCount = v; },
  get terminalUserScrolledUp() { return this.execution.executionUserScrolledUp; },
  set terminalUserScrolledUp(v) { this.execution.executionUserScrolledUp = !!v; },
  get activeTerminalTab() { return this.execution.executionActiveTab; },
  set activeTerminalTab(v) { this.execution.executionActiveTab = v; }
};

/* ================================================================
   INITIALIZATION
   ================================================================ */
document.addEventListener('DOMContentLoaded', () => {
  console.log('[App] AI CodeReview Pro UI initialized.');
  initSidebar();
  initMonacoEditor();
  initTerminalResize();
  loadHistory();
  preventDoubleSubmit();
  updateEditorStats();
  checkGeminiHealth();
});

/* ================================================================
   VS CODE MONACO EDITOR ENGINE & LINE-NUMBER SYNCHRONIZATION
   ================================================================ */
window.monacoEditor = null;
let monacoErrorDecorations = [];
let monacoActiveHighlightDecorations = [];
let isSyncingFromMonaco = false;
let isSyncingToMonaco = false;

const MONACO_LANGUAGE_MAP = {
  Python: 'python',
  C: 'c',
  'C++': 'cpp',
  Java: 'java',
  JavaScript: 'javascript',
  TypeScript: 'typescript',
  PHP: 'php',
  'C#': 'csharp',
  Go: 'go',
  Rust: 'rust',
  Ruby: 'ruby',
  HTML: 'html',
  CSS: 'css'
};

function getMonacoLanguageId(lang) {
  return MONACO_LANGUAGE_MAP[lang] || 'plaintext';
}

function bindBackingTextareaToMonaco(textarea) {
  if (!textarea || textarea._monacoValueBound) return;
  const nativeDesc = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value');
  if (!nativeDesc || !nativeDesc.get || !nativeDesc.set) return;

  Object.defineProperty(textarea, 'value', {
    get() {
      if (window.monacoEditor && !isSyncingToMonaco) {
        return window.monacoEditor.getValue();
      }
      return nativeDesc.get.call(this);
    },
    set(val) {
      const str = val == null ? '' : String(val);
      nativeDesc.set.call(this, str);
      if (window.monacoEditor && !isSyncingFromMonaco && window.monacoEditor.getValue() !== str) {
        isSyncingToMonaco = true;
        try {
          window.monacoEditor.setValue(str);
        } finally {
          isSyncingToMonaco = false;
        }
      }
    },
    configurable: true
  });
  textarea._monacoValueBound = true;
}

function initMonacoEditor() {
  const hostEl = document.getElementById('monacoEditor');
  const wrapperEl = document.getElementById('monacoEditorWrapper');
  const textareaEl = document.getElementById('codeEditor');

  if (!hostEl || !wrapperEl || !textareaEl) return;

  bindBackingTextareaToMonaco(textareaEl);
  initEditorResize();

  if (typeof window.require === 'undefined') {
    console.warn('[Editor] Monaco AMD loader unavailable; keeping fallback textarea.');
    return;
  }

  try {
    window.require.config({
      paths: {
        vs: 'https://cdn.jsdelivr.net/npm/monaco-editor@0.52.2/min/vs'
      }
    });

    window.require(['vs/editor/editor.main'], () => {
      if (window.monacoEditor) return;

      window.monaco.editor.defineTheme('codereview-vscode-dark', {
        base: 'vs-dark',
        inherit: true,
        rules: [],
        colors: {
          'editor.background': '#0f172a',
          'editor.foreground': '#f8fafc',
          'editorGutter.background': '#0b1120',
          'editorLineNumber.foreground': '#64748b',
          'editorLineNumber.activeForeground': '#e2e8f0',
          'editor.lineHighlightBackground': '#1e293b88',
          'editor.lineHighlightBorder': '#33415555',
          'editorIndentGuide.background1': '#1e293b',
          'editorIndentGuide.activeBackground1': '#475569',
          'editor.selectionBackground': '#3b82f644',
          'editorCursor.foreground': '#818cf8'
        }
      });

      const nativeDesc = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value');
      const initialCode = nativeDesc ? nativeDesc.get.call(textareaEl) : '';
      const initialLang = document.getElementById('langSelect')?.value || state.activeLanguage || 'Python';

      wrapperEl.classList.add('active');
      textareaEl.classList.add('monaco-hidden');

      window.monacoEditor = window.monaco.editor.create(hostEl, {
        value: initialCode,
        language: getMonacoLanguageId(initialLang),
        theme: 'codereview-vscode-dark',
        lineNumbers: 'on',
        lineNumbersMinChars: 4,
        glyphMargin: true,
        folding: true,
        renderLineHighlight: 'all',
        guides: {
          indentation: true,
          highlightActiveIndentation: true
        },
        fontFamily: "'JetBrains Mono', 'Cascadia Code', 'Fira Code', 'Consolas', monospace",
        fontLigatures: true,
        fontSize: 13.5,
        lineHeight: 22,
        tabSize: 4,
        insertSpaces: true,
        wordWrap: 'off',
        scrollBeyondLastLine: false,
        automaticLayout: true,
        smoothScrolling: true,
        cursorBlinking: 'smooth',
        minimap: { enabled: false },
        scrollbar: {
          verticalScrollbarSize: 10,
          horizontalScrollbarSize: 10
        },
        padding: { top: 10, bottom: 10 }
      });

      window.monacoEditor.onDidChangeModelContent(() => {
        if (isSyncingToMonaco) return;
        isSyncingFromMonaco = true;
        try {
          const val = window.monacoEditor.getValue();
          if (nativeDesc && nativeDesc.set) {
            nativeDesc.set.call(textareaEl, val);
          }
          if (monacoActiveHighlightDecorations.length) {
            monacoActiveHighlightDecorations = window.monacoEditor.deltaDecorations(monacoActiveHighlightDecorations, []);
          }
          onCodeInput();
        } finally {
          isSyncingFromMonaco = false;
        }
      });

      window.monacoEditor.onDidChangeCursorPosition((e) => {
        const posEl = document.getElementById('editorCursorPos');
        if (posEl && e && e.position) {
          posEl.textContent = `Ln ${e.position.lineNumber}, Col ${e.position.column}`;
        }
      });

      if (typeof ResizeObserver !== 'undefined') {
        const ro = new ResizeObserver(() => {
          window.monacoEditor?.layout();
        });
        ro.observe(wrapperEl);
      }

      updateEditorStats();
      updateChatCodeContext();
      console.log('[Editor] VS Code Monaco Editor active with built-in lineNumbers: "on".');
    });
  } catch (err) {
    console.warn('[Editor] Failed to initialize Monaco Editor, using fallback textarea:', err);
    wrapperEl.classList.remove('active');
    textareaEl.classList.remove('monaco-hidden');
  }
}

function initEditorResize() {
  const handle = document.getElementById('editorResizeHandle');
  const wrapper = document.getElementById('monacoEditorWrapper');
  if (!handle || !wrapper || handle._resizeBound) return;
  handle._resizeBound = true;

  let startY = 0;
  let startHeight = 0;
  let dragging = false;

  handle.addEventListener('mousedown', (e) => {
    dragging = true;
    startY = e.clientY;
    startHeight = wrapper.getBoundingClientRect().height;
    handle.classList.add('resizing');
    document.body.style.userSelect = 'none';
    e.preventDefault();
  });

  document.addEventListener('mousemove', (e) => {
    if (!dragging) return;
    const nextHeight = Math.max(220, Math.min(760, startHeight + (e.clientY - startY)));
    wrapper.style.height = `${nextHeight}px`;
    window.monacoEditor?.layout();
  });

  document.addEventListener('mouseup', () => {
    if (!dragging) return;
    dragging = false;
    handle.classList.remove('resizing');
    document.body.style.userSelect = '';
    window.monacoEditor?.layout();
  });
}

function syncMonacoLanguage(lang) {
  if (!window.monacoEditor || !window.monaco?.editor) return;
  const model = window.monacoEditor.getModel();
  if (model) {
    window.monaco.editor.setModelLanguage(model, getMonacoLanguageId(lang));
  }
}

function setEditorCode(code, language = null) {
  const val = code == null ? '' : String(code);
  const editor = document.getElementById('codeEditor');
  if (editor) {
    editor.value = val;
  }
  if (language) {
    syncMonacoLanguage(language);
  }
  clearEditorErrorHighlights();
  if (window.monacoEditor) {
    if (!val) {
      window.monacoEditor.setPosition({ lineNumber: 1, column: 1 });
      window.monacoEditor.setScrollTop(0);
      window.monacoEditor.setScrollLeft(0);
    }
    window.monacoEditor.render(true);
    window.monacoEditor.layout();
  }
  updateEditorStats();
  updateChatCodeContext();
}

function focusEditor() {
  if (window.monacoEditor) {
    window.monacoEditor.focus();
  } else {
    document.getElementById('codeEditor')?.focus();
  }
}

function clearEditorErrorHighlights() {
  if (!window.monacoEditor || !window.monaco?.editor) return;
  const model = window.monacoEditor.getModel();
  if (model) {
    window.monaco.editor.setModelMarkers(model, 'ai-code-review', []);
  }
  if (monacoErrorDecorations.length) {
    monacoErrorDecorations = window.monacoEditor.deltaDecorations(monacoErrorDecorations, []);
  }
  if (monacoActiveHighlightDecorations.length) {
    monacoActiveHighlightDecorations = window.monacoEditor.deltaDecorations(monacoActiveHighlightDecorations, []);
  }
}

function updateEditorErrorDecorations(errors) {
  if (!window.monacoEditor || !window.monaco?.editor) return;
  const model = window.monacoEditor.getModel();
  if (!model) return;

  const lineCount = model.getLineCount();
  const markers = [];
  const decorations = [];

  (errors || []).forEach((err) => {
    const rawLine = parseInt(err.line, 10);
    if (!rawLine || Number.isNaN(rawLine)) return;
    const line = Math.max(1, Math.min(rawLine, lineCount));
    const maxCol = model.getLineMaxColumn(line);
    const startCol = Math.max(1, Math.min(parseInt(err.column, 10) || 1, maxCol));
    const sev = String(err.severity || 'MEDIUM').toUpperCase();
    const isSevere = sev === 'CRITICAL' || sev === 'HIGH';

    markers.push({
      severity: isSevere ? window.monaco.MarkerSeverity.Error : window.monaco.MarkerSeverity.Warning,
      startLineNumber: line,
      startColumn: startCol,
      endLineNumber: line,
      endColumn: maxCol,
      message: `${err.problem || err.title || 'Issue'}: ${err.reason || err.correction || ''}`
    });

    decorations.push({
      range: new window.monaco.Range(line, 1, line, 1),
      options: {
        isWholeLine: true,
        className: isSevere ? 'monaco-error-line-highlight' : 'monaco-warning-line-highlight',
        glyphMarginClassName: isSevere ? 'monaco-error-glyph' : 'monaco-warning-glyph',
        glyphMarginHoverMessage: { value: `**Line ${line}:** ${err.problem || err.title || 'Code Defect'}` }
      }
    });
  });

  window.monaco.editor.setModelMarkers(model, 'ai-code-review', markers);
  monacoErrorDecorations = window.monacoEditor.deltaDecorations(monacoErrorDecorations, decorations);
}

function navigateToEditorLine(lineNumber, column = 1, severity = 'HIGH', label = '') {
  const line = parseInt(lineNumber, 10);
  if (!line || Number.isNaN(line) || line < 1) {
    focusEditor();
    return;
  }

  const editorContainer = document.getElementById('editorContainer');
  if (editorContainer) {
    editorContainer.scrollIntoView({ behavior: 'smooth', block: 'center' });
  }

  if (window.monacoEditor && window.monaco?.Range) {
    const model = window.monacoEditor.getModel();
    const totalLines = model ? model.getLineCount() : line;
    const safeLine = Math.max(1, Math.min(line, totalLines));
    const maxCol = model ? model.getLineMaxColumn(safeLine) : 1;
    const safeCol = Math.max(1, Math.min(parseInt(column, 10) || 1, maxCol));

    window.monacoEditor.revealLineInCenter(safeLine);
    window.monacoEditor.setPosition({ lineNumber: safeLine, column: safeCol });
    window.monacoEditor.focus();

    monacoActiveHighlightDecorations = window.monacoEditor.deltaDecorations(
      monacoActiveHighlightDecorations,
      [{
        range: new window.monaco.Range(safeLine, 1, safeLine, maxCol),
        options: {
          isWholeLine: true,
          className: 'monaco-active-jump-highlight'
        }
      }]
    );

    const posEl = document.getElementById('editorCursorPos');
    if (posEl) posEl.textContent = `Ln ${safeLine}, Col ${safeCol}`;
  } else {
    const ta = document.getElementById('codeEditor');
    if (ta) {
      const lines = (ta.value || '').split('\n');
      const safeLine = Math.max(1, Math.min(line, lines.length));
      let offset = 0;
      for (let i = 0; i < safeLine - 1; i++) {
        offset += lines[i].length + 1;
      }
      ta.focus();
      ta.setSelectionRange(offset, offset + (lines[safeLine - 1]?.length || 0));
      const lineHeight = 21.6;
      ta.scrollTop = Math.max(0, (safeLine - 4) * lineHeight);
    }
  }

  if (label) {
    showInfo(`Navigated to Line ${line}: ${label}`);
  }
}

function handleErrorCardClick(event, line, column, severity, encodedTitle) {
  if (event.target.closest('button') || event.target.closest('a')) return;
  const title = decodeURIComponent(encodedTitle || '');
  navigateToEditorLine(line, column, severity, title);
}

/* ================================================================
   SIDEBAR & DRAWER CONTROLS
   ================================================================ */
function initSidebar() {
  const btn = document.getElementById('sidebarToggle');
  if (btn) btn.addEventListener('click', toggleSidebar);
}

function toggleSidebar() {
  const sidebar = document.getElementById('sidebar');
  const mainArea = document.getElementById('mainArea');
  if (!sidebar) return;
  sidebar.classList.toggle('collapsed');
  if (mainArea) mainArea.classList.toggle('sidebar-collapsed');
}

function openSidebar() {
  document.getElementById('sidebar')?.classList.add('mobile-open');
  document.getElementById('sidebarOverlay')?.classList.add('active');
}

function closeSidebar() {
  document.getElementById('sidebar')?.classList.remove('mobile-open');
  document.getElementById('sidebarOverlay')?.classList.remove('active');
}

function toggleChatPanel() {
  const drawer = document.getElementById('chatDrawer');
  if (!drawer) return;
  drawer.classList.toggle('hidden');
  if (!drawer.classList.contains('hidden')) {
    updateChatCodeContext();
    document.getElementById('chatInput')?.focus();
  }
}

function openChatDrawer() {
  const drawer = document.getElementById('chatDrawer');
  if (drawer) {
    drawer.classList.remove('hidden');
    updateChatCodeContext();
    document.getElementById('chatInput')?.focus();
  }
}

function openChatWithCurrentCode() {
  const code = (document.getElementById('codeEditor')?.value || '').trim();
  openChatDrawer();
  const input = document.getElementById('chatInput');
  if (input) {
    if (code) {
      input.value = "Please review this code, explain line by line how it works, and point out any errors or optimization opportunities.";
    } else {
      input.value = "Hello! What programming questions can I help you with today?";
    }
    input.focus();
  }
}

function selectFeature(feature) {
  closeSidebar();
  if (feature === 'tutor') {
    openChatDrawer();
  } else {
    focusEditor();
  }
}

let currentActiveTool = 'security';
let lastToolResultRaw = '';

function quickSelectFeature(feature) {
  closeSidebar();
  if (['security', 'optimize', 'convert', 'testgen', 'docs'].includes(feature)) {
    openToolsModal(feature);
  } else if (feature === 'reports') {
    openReportsModal();
  } else if (feature === 'settings') {
    openSettingsModal();
  } else {
    runAnalyzeCode();
  }
}

function openToolsModal(tool) {
  currentActiveTool = tool;
  const modal = document.getElementById('toolsModal');
  if (!modal) return;
  modal.classList.remove('hidden');

  const titleEl = document.getElementById('toolsModalTitle');
  const descEl = document.getElementById('toolsModalDescription');
  const optionsEl = document.getElementById('toolsModalOptions');
  const execBtn = document.getElementById('toolsExecuteBtn');
  const outCont = document.getElementById('toolsModalOutputContainer');
  const outText = document.getElementById('toolsModalOutput');
  const applyBtn = document.getElementById('toolsApplyBtn');

  if (outCont) outCont.classList.add('hidden');
  if (outText) outText.textContent = '';
  if (optionsEl) optionsEl.style.display = (tool === 'convert') ? 'block' : 'none';

  const toolConfigs = {
    security: {
      title: '🛡️ Deep Security Vulnerability Scan',
      desc: 'Scans your source code for OWASP Top 10 vulnerabilities, CWE flaws, SQL/Command injections, hardcoded secrets, and unsafe API usages.',
      btn: 'Run Security Scan',
      canApply: false
    },
    optimize: {
      title: '⚡ Code & Algorithmic Optimization',
      desc: 'Refactors your code for minimal time and space complexity, eliminates redundant allocations, and provides Big-O algorithmic comparisons.',
      btn: 'Optimize Code',
      canApply: true
    },
    convert: {
      title: '🔄 Multi-Language Code Converter',
      desc: 'Translates source code to your desired target language while preserving logic, error handling, and language-specific idioms.',
      btn: 'Convert Language',
      canApply: true
    },
    testgen: {
      title: '🧪 Automated Unit Test Generator',
      desc: 'Generates an idiomatic, comprehensive test suite covering edge cases, happy paths, boundary conditions, and mock fixtures.',
      btn: 'Generate Tests',
      canApply: false
    },
    docs: {
      title: '📝 Automated Documentation Generator',
      desc: 'Generates complete documentation including API references, function docstrings, README instructions, and usage guides.',
      btn: 'Generate Docs',
      canApply: false
    }
  };

  const cfg = toolConfigs[tool] || toolConfigs.security;
  if (titleEl) titleEl.textContent = cfg.title;
  if (descEl) descEl.textContent = cfg.desc;
  if (execBtn) execBtn.textContent = cfg.btn;
  if (applyBtn) applyBtn.style.display = cfg.canApply ? 'inline-block' : 'none';

  const code = (document.getElementById('codeEditor')?.value || '').trim();
  if (code) {
    executeCurrentTool();
  }
}

function closeToolsModal() {
  document.getElementById('toolsModal')?.classList.add('hidden');
}

async function executeCurrentTool() {
  const code = (document.getElementById('codeEditor')?.value || '').trim();
  if (!code) {
    showError('Please paste or upload code in the editor first.');
    return;
  }

  const language = document.getElementById('langSelect')?.value || 'Python';
  const loading = document.getElementById('toolsModalLoading');
  const loadingText = document.getElementById('toolsModalLoadingText');
  const outCont = document.getElementById('toolsModalOutputContainer');
  const outText = document.getElementById('toolsModalOutput');
  const execBtn = document.getElementById('toolsExecuteBtn');

  if (loading) loading.classList.remove('hidden');
  if (loadingText) loadingText.textContent = `Analyzing with Gemini AI (${currentActiveTool})…`;
  if (outCont) outCont.classList.add('hidden');
  if (execBtn) execBtn.disabled = true;

  try {
    let endpoint = '/api/tools/security-scan';
    let payload = { code, language };

    if (currentActiveTool === 'optimize') {
      endpoint = '/api/tools/optimize-code';
    } else if (currentActiveTool === 'convert') {
      endpoint = '/api/tools/convert-language';
      const targetLang = document.getElementById('toolsTargetLangSelect')?.value || 'JavaScript';
      payload = { code, source_language: language, target_language: targetLang };
    } else if (currentActiveTool === 'testgen') {
      endpoint = '/api/tools/generate-tests';
    } else if (currentActiveTool === 'docs') {
      endpoint = '/api/tools/generate-docs';
    }

    const res = await fetch(endpoint, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });

    const data = await res.json().catch(() => ({}));
    if (loading) loading.classList.add('hidden');

    if (res.ok && data.success) {
      const resultText = data.security_report || data.optimized_code || data.converted_code || data.test_code || data.documentation || 'Completed successfully.';
      lastToolResultRaw = resultText;
      if (outText) outText.textContent = resultText;
      if (outCont) outCont.classList.remove('hidden');
      showInfo(`${currentActiveTool.toUpperCase()} completed successfully.`);
    } else {
      if (outText) outText.textContent = `Error: ${data.error || 'Failed to process request.'}`;
      if (outCont) outCont.classList.remove('hidden');
      showError(data.error || 'Tool execution failed.');
    }
  } catch (err) {
    if (loading) loading.classList.add('hidden');
    if (outText) outText.textContent = `Network error: ${err.message}`;
    if (outCont) outCont.classList.remove('hidden');
    showError(`Network connection error: ${err.message}`);
  } finally {
    if (execBtn) execBtn.disabled = false;
  }
}

function applyToolsResultToEditor() {
  if (!lastToolResultRaw) return;
  let cleanCode = lastToolResultRaw.trim();
  const fullFence = cleanCode.match(/^```[a-zA-Z0-9_+-]*\r?\n([\s\S]*?)\r?\n```$/);
  const embeddedFence = cleanCode.match(/```[a-zA-Z0-9_+-]*\r?\n([\s\S]*?)\r?\n```/);
  if (fullFence) {
    cleanCode = fullFence[1];
  } else if (embeddedFence) {
    cleanCode = embeddedFence[1];
  }

  let nextLang = document.getElementById('langSelect')?.value || state.activeLanguage || 'Python';
  if (currentActiveTool === 'convert') {
    const targetLang = document.getElementById('toolsTargetLangSelect')?.value;
    if (targetLang) {
      nextLang = targetLang;
      const langSelect = document.getElementById('langSelect');
      if (langSelect) langSelect.value = targetLang;
      state.activeLanguage = targetLang;
      state.detectedLanguage = targetLang;
    }
  }

  setEditorCode(cleanCode, nextLang);
  onCodeInput();
  showInfo('Code applied to main editor.');
  closeToolsModal();
}

function copyToolsResult() {
  if (!lastToolResultRaw) return;
  navigator.clipboard.writeText(lastToolResultRaw).then(() => {
    showInfo('Copied to clipboard!');
  }).catch(() => {
    showError('Failed to copy to clipboard.');
  });
}

async function openReportsModal() {
  closeSidebar();
  const modal = document.getElementById('reportsModal');
  if (!modal) return;
  modal.classList.remove('hidden');

  const activeBox = document.getElementById('reportsActiveSession');
  const noSessionBox = document.getElementById('reportsNoSession');

  if (state.lastSessionId && state.lastFindings) {
    if (activeBox) activeBox.classList.remove('hidden');
    if (noSessionBox) noSessionBox.classList.add('hidden');

    const scoreVal = document.getElementById('overallScoreVal')?.textContent || '--';
    const langVal = document.getElementById('langSelect')?.value || 'Python';
    const issuesCount = state.lastFindings.length || 0;

    const reportsScore = document.getElementById('reportsScore');
    const reportsLang = document.getElementById('reportsLang');
    const reportsIssuesCount = document.getElementById('reportsIssuesCount');

    if (reportsScore) reportsScore.textContent = scoreVal;
    if (reportsLang) reportsLang.textContent = langVal;
    if (reportsIssuesCount) reportsIssuesCount.textContent = issuesCount;
  } else {
    if (activeBox) activeBox.classList.add('hidden');
    if (noSessionBox) noSessionBox.classList.remove('hidden');
  }

  const historyBox = document.getElementById('reportsHistoryList');
  if (historyBox) {
    try {
      const res = await fetch('/api/review/history');
      if (res.ok) {
        const data = await res.json();
        if (data.history && data.history.length > 0) {
          historyBox.innerHTML = data.history.map(item => `
            <div style="display:flex;justify-content:space-between;align-items:center;padding:8px;border-bottom:1px solid var(--border);font-size:13px;">
              <div>
                <strong>${escHtml(item.filename || 'Untitled')}</strong> (${escHtml(item.language || 'Code')})
                <span style="color:var(--text-muted);font-size:11px;margin-left:8px;">${item.score !== undefined ? 'Score: ' + item.score + '/100' : ''}</span>
              </div>
              <div style="display:flex;gap:6px;">
                <button class="tool-btn" style="padding:2px 8px;font-size:11px;" onclick="loadSession('${item.id}'); closeReportsModal();">Load</button>
                <a class="tool-btn" style="padding:2px 8px;font-size:11px;text-decoration:none;" href="/api/report/${item.id}/pdf" target="_blank">PDF</a>
              </div>
            </div>
          `).join('');
        } else {
          historyBox.innerHTML = '<div style="color:var(--text-muted);font-size:12px;padding:8px;">No review sessions recorded yet.</div>';
        }
      }
    } catch (_) {
      historyBox.innerHTML = '<div style="color:var(--text-muted);font-size:12px;padding:8px;">Could not load review history.</div>';
    }
  }
}

function closeReportsModal() {
  document.getElementById('reportsModal')?.classList.add('hidden');
}

async function openSettingsModal() {
  closeSidebar();
  const modal = document.getElementById('settingsModal');
  if (!modal) return;
  modal.classList.remove('hidden');

  try {
    const res = await fetch('/api/tools/settings');
    if (res.ok) {
      const data = await res.json();
      if (data.settings) {
        const langEl = document.getElementById('settingsDefaultLang');
        const modelEl = document.getElementById('settingsAiModel');
        if (langEl && data.settings.default_language) langEl.value = data.settings.default_language;
        if (modelEl && data.settings.ai_model) modelEl.value = data.settings.ai_model;
      }
    }
  } catch (_) {}
}

function closeSettingsModal() {
  document.getElementById('settingsModal')?.classList.add('hidden');
}

async function saveUserSettings() {
  const defaultLang = document.getElementById('settingsDefaultLang')?.value || 'Python';
  const aiModel = document.getElementById('settingsAiModel')?.value || 'gemini-2.5-flash';
  const resMsg = document.getElementById('settingsSaveResult');

  try {
    const res = await fetch('/api/tools/settings', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        default_language: defaultLang,
        ai_model: aiModel,
        auto_detect_language: true
      })
    });
    const data = await res.json().catch(() => ({}));
    if (res.ok && data.success) {
      if (resMsg) {
        resMsg.textContent = '✓ Preferences saved successfully!';
        resMsg.className = 'key-result-msg success';
        resMsg.classList.remove('hidden');
      }
      showInfo('Preferences saved.');
      setTimeout(closeSettingsModal, 1200);
    } else {
      if (resMsg) {
        resMsg.textContent = `❌ ${data.error || 'Failed to save settings.'}`;
        resMsg.className = 'key-result-msg error';
        resMsg.classList.remove('hidden');
      }
    }
  } catch (err) {
    if (resMsg) {
      resMsg.textContent = `Network error: ${err.message}`;
      resMsg.className = 'key-result-msg error';
      resMsg.classList.remove('hidden');
    }
  }
}

function startNewReview() {
  closeSidebar();
  clearEditor();
  state.lastSessionId = null;
  state.activeFileName = null;
  state.originalCode = '';
  state.fixedCode = '';
  state.lastFindings = [];
  state.chatHistory = [];
  document.getElementById('reviewResultsContainer')?.classList.add('hidden');
  document.getElementById('downloadPdfBtn')?.style.setProperty('display', 'none');
  document.getElementById('undoChangesBtn')?.classList.add('hidden');
  document.getElementById('compareDiffBtn')?.classList.add('hidden');
  toggleTerminal(false);
  showInfo('Ready for a new code review.');
}

/* ================================================================
   PROGRAMMING LANGUAGE DETECTION & VALIDATION (10 Languages)
   ================================================================ */

function detectLanguageClientSide(code) {
  if (!code || !code.trim()) return 'Python';

  // 1. C# Signatures
  if (/\busing\s+System(?:\.[a-zA-Z0-9_]+)*;|\bnamespace\s+[A-Za-z_]|\bConsole\.WriteLine\s*\(/.test(code)) {
    return 'C#';
  }

  // 2. Go Signatures
  if (/\bpackage\s+main\b|\bfunc\s+main\s*\(\s*\)|\bimport\s+(?:\(\s*["']fmt["']|["']fmt["'])/.test(code)) {
    return 'Go';
  }

  // 3. Rust Signatures
  if (/\bfn\s+main\s*\(\s*\)|\bprintln!\s*\(|\blet\s+mut\s+[a-zA-Z_]|\bimpl\s+[A-Z]/.test(code)) {
    return 'Rust';
  }

  // 4. Ruby Signatures
  if (/\bdef\s+[a-z_]\w*[\s\S]*?\bend\b|\bputs\s+['"\$]|\brequire\s+['"][a-z_]/.test(code) && !/def\s+\w+.*:/.test(code)) {
    return 'Ruby';
  }

  // 5. C++ Signatures
  if (/#include\s*<(?:iostream|vector|string|algorithm)>|\bstd::|\busing\s+namespace\s+std|\bcout\s*<<|\bcin\s*>>/.test(code)) {
    return 'C++';
  }

  // 6. C Signatures
  if (/#include\s*<(?:stdio|stdlib|string)\.h>|\bprintf\s*\(|\bscanf\s*\(|\bint\s+main\s*\(|\bmalloc\s*\(/.test(code)) {
    return 'C';
  }

  // 7. Java Signatures
  if (/\bpublic\s+class\b|\bpublic\s+static\s+void\s+main|\bSystem\.(?:out|err)\.print/.test(code)) {
    return 'Java';
  }

  // 8. PHP Signatures
  if (/<\?php|\$[a-zA-Z_]\w*\s*=|\becho\s+['"\$]/.test(code)) {
    return 'PHP';
  }

  // 9. JavaScript Signatures
  if (/\b(?:const|let|var)\s+[a-zA-Z_$]|\bconsole\.(?:log|error)|\bfunction\s*\w*\s*\(|=>\s*\{/.test(code)) {
    return 'JavaScript';
  }

  // 10. Python Signatures
  if (/^\s*def\s+\w+\s*\(|^\s*class\s+\w+.*:|^\s*(?:import\s+\w+|from\s+\w+\s+import)|\bprint\s*\(|if\s+__name__\s*==/.test(code)) {
    return 'Python';
  }

  return 'Python';
}

function onCodeInput() {
  updateEditorStats();
  const code = getActiveEditorCode().trim();
  if (code.length < 15) {
    dismissMismatchAlert();
    return;
  }

  const detected = detectLanguageClientSide(code);
  state.detectedLanguage = detected;

  const sel = document.getElementById('langSelect');
  const selected = sel ? sel.value : 'Python';

  const badge = document.getElementById('detectedLangBadge');
  if (badge) {
    badge.textContent = `Auto: ${detected}`;
    badge.classList.remove('hidden');
  }

  const isCompat = (selected === 'C' && detected === 'C++') || (selected === 'C++' && detected === 'C');
  if (selected !== detected && !isCompat) {
    showMismatchAlert(detected, selected);
  } else {
    dismissMismatchAlert();
  }

  updateChatCodeContext();
}

function onManualLanguageChange() {
  const sel = document.getElementById('langSelect');
  if (!sel) return;
  state.activeLanguage = sel.value;
  syncMonacoLanguage(sel.value);
  onCodeInput();
}

function showMismatchAlert(detected, selected) {
  state.isMismatch = true;
  const alertEl = document.getElementById('languageMismatchAlert');
  const msgEl = document.getElementById('mismatchMessage');
  const targetSpan = document.getElementById('mismatchTargetLang');

  if (alertEl && msgEl && targetSpan) {
    msgEl.textContent = `Language Mismatch: Detected ${detected} syntax in editor, but '${selected}' is selected.`;
    targetSpan.textContent = detected;
    alertEl.classList.remove('hidden');
  }
}

function dismissMismatchAlert() {
  state.isMismatch = false;
  document.getElementById('languageMismatchAlert')?.classList.add('hidden');
}

function applyDetectedLanguage() {
  const sel = document.getElementById('langSelect');
  if (sel && state.detectedLanguage) {
    sel.value = state.detectedLanguage;
    state.activeLanguage = state.detectedLanguage;
    syncMonacoLanguage(state.detectedLanguage);
    dismissMismatchAlert();
    showInfo(`Switched language selector to ${state.detectedLanguage}.`);
  }
}

function updateEditorStats() {
  const code = getActiveEditorCode() || '';
  const lines = code ? code.split('\n').length : 0;
  const chars = code.length;
  const statsEl = document.getElementById('editorStats');
  if (statsEl) {
    statsEl.textContent = `${lines} ${lines === 1 ? 'line' : 'lines'} (${chars} chars)`;
  }
}

function updateChatCodeContext() {
  const rawCode = getActiveEditorCode() || '';
  const code = rawCode.trim();
  const pill = document.getElementById('chatCodeContextPill');
  const sel = document.getElementById('langSelect');
  const lang = sel ? sel.value : 'Code';

  if (pill) {
    if (code.length > 0) {
      const lineCount = rawCode.replace(/\r\n/g, '\n').split('\n').length;
      pill.textContent = `Attached: ${lang} (${lineCount} lines)`;
      pill.className = 'context-pill active';
    } else {
      pill.textContent = 'No Code Attached';
      pill.className = 'context-pill';
    }
  }
}

/* ================================================================
   FILE UPLOAD & CLEAR
   ================================================================ */
function handleFileUpload(event) {
  const file = event.target.files?.[0];
  if (!file) return;

  if (file.size > 10 * 1024 * 1024) {
    showError('File exceeds 10 MB limit.');
    return;
  }

  const reader = new FileReader();
  reader.onload = (e) => {
    const content = String(e.target.result || '').replace(/\r\n/g, '\n');

    const ext = file.name.split('.').pop()?.toLowerCase();
    const extMap = {
      py: 'Python', c: 'C', h: 'C', cpp: 'C++', hpp: 'C++', cc: 'C++',
      java: 'Java', js: 'JavaScript', jsx: 'JavaScript', ts: 'TypeScript', tsx: 'TypeScript',
      php: 'PHP', cs: 'C#', go: 'Go', rs: 'Rust', rb: 'Ruby',
      html: 'HTML', htm: 'HTML', css: 'CSS'
    };
    const detectedFromExt = extMap[ext] || detectLanguageClientSide(content);
    const sel = document.getElementById('langSelect');
    if (sel) sel.value = detectedFromExt;

    state.activeLanguage = detectedFromExt;
    state.detectedLanguage = detectedFromExt;
    state.activeFileName = file.name;

    setEditorCode(content, detectedFromExt);
    dismissMismatchAlert();
    showInfo(`Loaded ${file.name} (${detectedFromExt}, ${content.split('\n').length} lines).`);
  };

  reader.readAsText(file);
  event.target.value = '';
}

function clearEditor() {
  setEditorCode('');
  const posEl = document.getElementById('editorCursorPos');
  if (posEl) posEl.textContent = 'Ln 1, Col 1';
  dismissMismatchAlert();
  document.getElementById('detectedLangBadge')?.classList.add('hidden');
}

/* ================================================================
   CODE REVIEW PIPELINE & 100-POINT SCORING RUBRIC
   ================================================================ */

async function runAnalyzeCode() {
  if (state.analysis.analysisLoading) return;

  const rawCode = getActiveEditorCode() || '';
  const code = rawCode.replace(/\r\n/g, '\n');

  if (!code.trim()) {
    showError('Please paste or upload source code to analyze.');
    focusEditor();
    return;
  }

  const sel = document.getElementById('langSelect');
  const language = sel ? sel.value : 'Python';

  const analysisId = 'analysis_' + Date.now();
  state.analysis.analysisRequestId = analysisId;
  state.analysis.analysisLoading = true;
  state.analysis.analysisError = null;
  state.analysis.analysisVersion = (state.analysis.analysisVersion || 0) + 1;
  state.originalCode = code;
  setAnalyzeBtnLoading(true);

  const container = document.getElementById('reviewResultsContainer');
  const loading = document.getElementById('resultsLoading');
  const content = document.getElementById('reviewResultsContent');

  container?.classList.remove('hidden');
  loading?.classList.remove('hidden');
  content?.classList.add('hidden');

  try {
    const res = await fetch('/api/review/', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ code: code, language: language })
    });

    const data = await res.json();
    loading?.classList.add('hidden');

    // Discard if a newer analysis was triggered
    if (state.analysis.analysisRequestId !== analysisId) return;

    if (!res.ok || !data.success) {
      state.analysis.analysisError = data.error || 'Review analysis failed.';
      showError(data);
      return;
    }

    state.analysis.analysisResult = data.result;
    content?.classList.remove('hidden');
    state.lastSessionId = data.result._session_id || null;
    state.lastFindings = data.result.errors_found || [];

    renderReviewReport(data.result, data.language || language);
    loadHistory();

    const pdfBtn = document.getElementById('downloadPdfBtn');
    if (pdfBtn && state.lastSessionId) pdfBtn.style.removeProperty('display');

    // Never scroll away from terminal if terminal is visible or currently executing
    const term = document.getElementById('terminalSection');
    const termIsVisible = term && !term.classList.contains('hidden');
    if (!termIsVisible && !state.execution.executionLoading) {
      container?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    } else {
      showInfo('✓ Code review complete! Click "📋 Report ↓" to view analysis below.');
    }
    updateJumpNavButtons();

  } catch (err) {
    loading?.classList.add('hidden');
    state.analysis.analysisError = err.message;
    showError(`Network connection error: ${err.message}`);
  } finally {
    if (state.analysis.analysisRequestId === analysisId) {
      state.analysis.analysisLoading = false;
      setAnalyzeBtnLoading(false);
    }
    // Guarantee Run Code button is never disabled by review completion
    const execBtn = document.getElementById('execBtn');
    if (execBtn && !state.execution.executionLoading) {
      execBtn.disabled = false;
    }
  }
}

function setAnalyzeBtnLoading(isLoading) {
  state.analysis.analysisLoading = isLoading;
  const btn = document.getElementById('runBtn');
  const icon = document.getElementById('runBtnIcon');
  const text = document.getElementById('runBtnText');

  if (!btn) return;
  btn.disabled = isLoading;
  if (isLoading) {
    if (icon) icon.textContent = '⏳';
    if (text) text.textContent = 'Analyzing…';
  } else {
    if (icon) icon.textContent = '▶';
    if (text) text.textContent = 'Analyze Code';
  }

  // Ensure execution button remains independent and enabled if not running
  const execBtn = document.getElementById('execBtn');
  if (execBtn && !state.execution.executionLoading) {
    execBtn.disabled = false;
  }
}

function renderReviewReport(report, language) {
  if (!report) return;

  // 1. Overall Score & Grade
  const scoreVal = document.getElementById('overallScoreVal');
  const gradeBadge = document.getElementById('gradeBadge');
  const titleEl = document.getElementById('reviewLanguageTitle');
  const sumEl = document.getElementById('reviewExecutiveSummary');
  const noticeEl = document.getElementById('setupNoticeAlert');

  const score = report.overall_score ?? 80;
  const grade = report.grade || (score >= 90 ? 'A' : score >= 75 ? 'B' : score >= 60 ? 'C' : score >= 45 ? 'D' : 'F');

  if (scoreVal) scoreVal.textContent = score;
  if (gradeBadge) {
    gradeBadge.textContent = `Grade: ${grade}`;
    gradeBadge.className = `score-grade-badge grade-${grade.toLowerCase().replace('+', '-plus')}`;
  }
  if (titleEl) titleEl.textContent = `${language} Source Code Review`;
  if (sumEl) sumEl.textContent = report.summary || 'Analysis complete.';

  if (noticeEl) {
    if (report.setup_notice) {
      noticeEl.textContent = `ℹ️ ${report.setup_notice}`;
      noticeEl.classList.remove('hidden');
    } else {
      noticeEl.classList.add('hidden');
    }
  }

  // 2. 100-Point Rubric Table with Mandatory Explanations
  const rubricTbody = document.getElementById('rubricTableBody');
  if (rubricTbody && report.rubric_breakdown) {
    rubricTbody.innerHTML = '';
    const rb = report.rubric_breakdown;

    const categories = [
      { key: 'correctness_and_logic', label: '1. Correctness and Logic', max: 30 },
      { key: 'code_quality_and_readability', label: '2. Code Quality & Maintainability', max: 20 },
      { key: 'error_handling_and_reliability', label: '3. Reliability & Error Handling', max: 15 },
      { key: 'security', label: '4. Security', max: 20 },
      { key: 'performance_and_efficiency', label: '5. Performance & Optimization', max: 15 },
    ];

    categories.forEach(cat => {
      const cData = rb[cat.key] || {};
      const awarded = cData.marks_awarded ?? cat.max;
      const deducted = cData.marks_deducted ?? Math.max(0, cat.max - awarded);
      const deductions = cData.deductions || [];
      const recommendation = cData.recommended_improvement || 'No defects identified.';

      const tr = document.createElement('tr');
      let deductionsHtml = '<span style="color:var(--success)">✓ Full marks awarded — No defects identified.</span>';
      if (deductions.length > 0) {
        deductionsHtml = deductions.map(d => `
          <div style="margin-bottom:5px">
            <span style="color:var(--danger);font-weight:700">-${d.points || 0} pts:</span>
            ${d.line ? `<button type="button" class="rubric-line-chip" onclick="navigateToEditorLine(${parseInt(d.line, 10)}, ${parseInt(d.column, 10) || 1}, 'HIGH', 'Rubric Deduction')" title="Jump to Line ${d.line}">[Line ${d.line}${d.column ? `:${d.column}` : ''}]</button>` : ''}
            <span>${escHtml(d.reason || d.title || 'Deduction')}</span>
          </div>
        `).join('');
      }

      tr.innerHTML = `
        <td><strong>${cat.label}</strong></td>
        <td style="text-align:center">${cat.max}</td>
        <td style="text-align:center;font-weight:800;color:${awarded === cat.max ? 'var(--success)' : awarded < cat.max * 0.7 ? 'var(--danger)' : 'var(--warning)'}">
          ${awarded} / ${cat.max}
          ${deducted > 0 ? `<div style="font-size:11px;color:var(--danger)">(-${deducted} pts)</div>` : ''}
        </td>
        <td>
          ${deductionsHtml}
          <div style="margin-top:6px;font-size:12px;color:var(--text);border-top:1px dashed var(--border);padding-top:4px;">
            <strong>💡 Recommended improvement:</strong> ${escHtml(recommendation)}
          </div>
        </td>
      `;
      rubricTbody.appendChild(tr);
    });
  }

  // 3. Section A: Errors Found, Root Cause Analysis & Teacher-Guided Explanations
  const errorsContainer = document.getElementById('errorsListContainer');
  const errorsBadge = document.getElementById('errorsCountBadge');
  const errors = report.errors_found || [];

  // Synchronize Monaco Editor markers & gutter highlights with current report
  updateEditorErrorDecorations(errors);

  if (errorsBadge) errorsBadge.textContent = `${errors.length} detected`;
  if (errorsContainer) {
    if (errors.length === 0) {
      errorsContainer.innerHTML = '<p style="color:var(--success)">✅ No syntax or logical errors detected in the submitted code.</p>';
      document.getElementById('fixAllBtn')?.classList.add('hidden');
    } else {
      document.getElementById('fixAllBtn')?.classList.remove('hidden');

      let rootCauseHtml = '';
      if (report.root_cause_analysis && report.root_cause_analysis.has_multiple_errors) {
        const rc = report.root_cause_analysis;
        rootCauseHtml = `
          <div style="background:rgba(99,102,241,0.07);border:1px solid rgba(99,102,241,0.3);border-radius:8px;padding:12px 16px;margin-bottom:16px;">
            <div style="display:flex;align-items:center;gap:8px;font-weight:700;color:var(--primary);font-size:14px;margin-bottom:6px;">
              <span>🎯 Teacher's Debugging Strategy & Priority Order</span>
            </div>
            <div style="font-size:13px;margin-bottom:6px;">
              <strong>Earliest Root Cause:</strong> <span style="color:var(--danger);font-weight:600;">${escHtml(rc.earliest_root_cause || 'Identified below')}</span>
            </div>
            <div style="font-size:12.5px;color:var(--text);margin-bottom:8px;line-height:1.4;">
              ${escHtml(rc.explanation || '')}
            </div>
            ${rc.recommended_fixing_order && rc.recommended_fixing_order.length ? `
              <div style="font-size:12.5px;margin-bottom:4px;"><strong>Recommended Fixing Order:</strong></div>
              <ul style="margin:0 0 6px 18px;font-size:12.5px;color:var(--text);">
                ${rc.recommended_fixing_order.map(step => `<li>${escHtml(step)}</li>`).join('')}
              </ul>
            ` : ''}
            ${rc.cascading_effects && rc.cascading_effects.length ? `
              <div style="font-size:11.5px;color:var(--warning);margin-top:4px;">
                ⚠️ <em>Cascading Notes:</em> ${rc.cascading_effects.map(ce => escHtml(ce)).join(' ')}
              </div>
            ` : ''}
          </div>
        `;
      }

      errorsContainer.innerHTML = rootCauseHtml + errors.map((err, idx) => {
        const errLine = parseInt(err.line, 10) || 0;
        const errCol = parseInt(err.column, 10) || 1;
        const errSev = escHtml(err.severity || 'Medium');
        const errTitle = err.problem || err.title || 'Code Defect';
        const encodedTitle = encodeURIComponent(errTitle);
        const locationLabel = err.location || ('Line ' + (err.line || '?') + (err.column ? ', Column ' + err.column : ''));

        return `
        <div class="issue-item ${errLine > 0 ? 'has-line-nav' : ''}" ${errLine > 0 ? `onclick="handleErrorCardClick(event, ${errLine}, ${errCol}, '${errSev}', '${encodedTitle}')" title="Click to jump to Line ${errLine} in editor"` : ''}>
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;flex-wrap:wrap;gap:6px;">
            <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;">
              <span class="sev-badge sev-${(err.severity || 'medium').toLowerCase()}">${errSev}</span>
              <span class="count-pill" style="font-size:11px;">${escHtml(err.stage || (err.layer + ' Stage') || 'Logic Layer')}</span>
              <span class="count-pill" style="font-weight:700;background:var(--bg3);font-size:11px;">
                ${err.is_root_cause ? '🎯 Fix Priority #1 (Root Cause)' : (err.fix_order ? `Fix Priority #${err.fix_order}` : 'Issue')}
              </span>
              ${err.confirmed_error ? '<span class="count-pill" style="background:rgba(34,197,94,0.15);color:var(--success);font-size:11px;">✓ Confirmed Error</span>' : '<span class="count-pill" style="font-size:11px;">💡 Suggestion</span>'}
            </div>
            <div style="display:flex;align-items:center;gap:8px;">
              ${errLine > 0 ? `<button type="button" class="error-location-btn" onclick="event.stopPropagation(); navigateToEditorLine(${errLine}, ${errCol}, '${errSev}', decodeURIComponent('${encodedTitle}'))" title="Navigate to Line ${errLine}">📍 Go to Line ${errLine}</button>` : ''}
              <button class="fix-single-btn" onclick="event.stopPropagation(); fixSpecificError(${idx})">⚡ Fix This Error</button>
            </div>
          </div>
          <div class="issue-body">
            <div style="font-size:14.5px;color:var(--text);margin-bottom:6px;">
              <strong>Problem:</strong> ${escHtml(errTitle)}
            </div>
            <div style="font-size:12.5px;color:var(--text-muted);margin-bottom:6px;">
              📍 <strong>Location:</strong>
              ${errLine > 0 ? `<button type="button" class="rubric-line-chip" onclick="event.stopPropagation(); navigateToEditorLine(${errLine}, ${errCol}, '${errSev}', decodeURIComponent('${encodedTitle}'))">${escHtml(locationLabel)}</button>` : escHtml(locationLabel)}
            </div>
            ${err.problematic_code ? `<pre class="issue-code-snippet" style="margin-bottom:8px;"><code>${escHtml(err.problematic_code)}</code></pre>` : ''}
            <div style="font-size:13px;color:var(--text);margin-top:6px;line-height:1.5;">
              <strong>Reason:</strong> ${escHtml(err.reason || err.why_it_is_a_problem || '')}
            </div>
            <div style="font-size:13px;color:#f87171;margin-top:4px;line-height:1.4;">
              <strong>Impact:</strong> ${escHtml(err.impact || err.how_it_affects_execution || '')}
            </div>
            <div style="font-size:13px;color:var(--success);margin-top:4px;line-height:1.4;">
              <strong>Correction:</strong> ${escHtml(err.correction || err.suggested_correction || '')}
            </div>
            ${err.example ? `
              <div style="margin-top:6px;">
                <strong style="font-size:12.5px;color:var(--text-muted);">Example Corrected Code:</strong>
                <pre class="issue-code-snippet" style="border-left: 3px solid var(--success);margin-top:3px;background:rgba(34,197,94,0.06);"><code>${escHtml(err.example)}</code></pre>
              </div>
            ` : ''}
            <div style="background:rgba(99,102,241,0.08);border:1px solid rgba(99,102,241,0.25);border-radius:6px;padding:8px 12px;margin-top:8px;font-size:13px;line-height:1.5;">
              <strong style="color:var(--primary);">🧑‍🏫 Teacher's Explanation:</strong>
              <span style="color:var(--text);margin-left:4px;">${escHtml(err.teacher_explanation || err.explanation || '')}</span>
            </div>
            ${err.cascading_explanation ? `
              <div style="font-size:11.5px;color:var(--text-muted);margin-top:6px;font-style:italic;">
                ℹ️ ${escHtml(err.cascading_explanation)}
              </div>
            ` : ''}
          </div>
        </div>
      `;
      }).join('');
    }
  }

  // 4. Section B: Code Quality Feedback
  const qualityContainer = document.getElementById('qualityListContainer');
  const q = report.code_quality_feedback || {};
  if (qualityContainer) {
    qualityContainer.innerHTML = `
      <ul class="result-list">
        <li><strong>Readability:</strong> ${escHtml(q.readability || 'Standard readability conventions observed.')}</li>
        <li><strong>Naming Conventions:</strong> ${escHtml(q.naming_conventions || 'Identifiers follow language conventions.')}</li>
        <li><strong>Code Structure:</strong> ${escHtml(q.code_structure || 'Modular structure.')}</li>
        <li><strong>Maintainability:</strong> ${escHtml(q.maintainability || 'Maintainable structure.')}</li>
        <li><strong>Reusability:</strong> ${escHtml(q.reusability || 'Code is modular.')}</li>
      </ul>
    `;
  }

  // 5. Section C: Security Analysis
  const secContainer = document.getElementById('securityListContainer');
  const secRiskBadge = document.getElementById('securityRiskBadge');
  const sec = report.security_analysis || {};
  const vulns = sec.vulnerabilities || [];

  if (secRiskBadge) {
    const risk = sec.overall_risk || 'None';
    secRiskBadge.textContent = `${risk} Risk`;
    secRiskBadge.className = `count-pill sev-${risk.toLowerCase()}`;
  }

  if (secContainer) {
    if (vulns.length === 0) {
      secContainer.innerHTML = '<p style="color:var(--success)">✅ No security vulnerabilities detected in the analyzed code snippet.</p>';
    } else {
      secContainer.innerHTML = vulns.map(v => `
        <div class="issue-item ${v.line ? 'has-line-nav' : ''}" ${v.line ? `onclick="navigateToEditorLine(${parseInt(v.line, 10)}, 1, '${escHtml(v.severity || 'HIGH')}', '${encodeURIComponent(v.title || 'Security Risk')}')" title="Click to jump to Line ${v.line}"` : ''}>
          <span class="sev-badge sev-${(v.severity || 'medium').toLowerCase()}">${escHtml(v.severity || 'Medium')}</span>
          <div class="issue-body">
            <div class="issue-desc"><strong>${escHtml(v.title || 'Security Risk')}</strong></div>
            ${v.line ? `<div class="issue-line"><button type="button" class="rubric-line-chip" onclick="event.stopPropagation(); navigateToEditorLine(${parseInt(v.line, 10)}, 1, '${escHtml(v.severity || 'HIGH')}', decodeURIComponent('${encodeURIComponent(v.title || 'Security Risk')}'))">Line ${v.line}</button></div>` : ''}
            <div>${escHtml(v.description || '')}</div>
            ${v.impact ? `<div style="font-size:12px;color:var(--danger);margin-top:2px">Impact: ${escHtml(v.impact)}</div>` : ''}
            ${v.fix ? `<div class="issue-fix">Fix: ${escHtml(v.fix)}</div>` : ''}
          </div>
        </div>
      `).join('');
    }
  }

  // 6. Section D: Performance & Complexity
  const perfContainer = document.getElementById('performanceListContainer');
  const p = report.performance_analysis || {};
  if (perfContainer) {
    const ops = p.inefficient_operations || [];
    const suggestions = p.optimization_suggestions || [];

    perfContainer.innerHTML = `
      <div style="display:flex;gap:20px;margin-bottom:12px">
        <div><strong>Time Complexity:</strong> <code style="background:var(--bg3);padding:2px 8px;border-radius:4px">${escHtml(p.time_complexity || 'O(N)')}</code></div>
        <div><strong>Space Complexity:</strong> <code style="background:var(--bg3);padding:2px 8px;border-radius:4px">${escHtml(p.space_complexity || 'O(1)')}</code></div>
      </div>
      ${ops.length ? `<div style="margin-bottom:8px"><strong>Inefficient Constructs:</strong><ul>${ops.map(o => `<li>${escHtml(o)}</li>`).join('')}</ul></div>` : ''}
      <div><strong>Optimization Suggestions:</strong><ul>${suggestions.map(s => `<li>${escHtml(s)}</li>`).join('')}</ul></div>
    `;
  }

  // 7. Section E: Corrected Code
  const correctedCodeEl = document.getElementById('correctedCodeText');
  if (correctedCodeEl) {
    correctedCodeEl.textContent = report.corrected_code || '// No corrections generated';
  }

  // 8. Section F: Final Feedback
  const finalContainer = document.getElementById('finalFeedbackContainer');
  const f = report.final_feedback || {};
  if (finalContainer) {
    const strengths = f.strengths || [];
    const weaknesses = f.weaknesses || [];
    const prio = f.priority_improvements || [];
    const recs = f.final_recommendations || [];

    finalContainer.innerHTML = `
      ${strengths.length ? `<div style="margin-bottom:10px"><strong style="color:var(--success)">Key Strengths:</strong><ul>${strengths.map(s => `<li>${escHtml(s)}</li>`).join('')}</ul></div>` : ''}
      ${weaknesses.length ? `<div style="margin-bottom:10px"><strong style="color:var(--warning)">Areas for Improvement:</strong><ul>${weaknesses.map(w => `<li>${escHtml(w)}</li>`).join('')}</ul></div>` : ''}
      ${prio.length ? `<div style="margin-bottom:10px"><strong style="color:var(--danger)">Priority Fixes:</strong><ul>${prio.map(item => `<li>${escHtml(item)}</li>`).join('')}</ul></div>` : ''}
      ${recs.length ? `<div><strong>Recommendations:</strong><ul>${recs.map(r => `<li>${escHtml(r)}</li>`).join('')}</ul></div>` : ''}
    `;
  }
}

/* ================================================================
   AUTOMATIC ERROR CORRECTION & DIFF VIEWER
   ================================================================ */

async function fixSpecificError(findingIdx) {
  const finding = state.lastFindings[findingIdx];
  if (!finding) return showError('Defect details not found.');

  const editor = document.getElementById('codeEditor');
  const code = editor?.value || '';
  const language = document.getElementById('langSelect')?.value || 'Python';

  showInfo(`Generating correction for ${finding.title}…`);

  try {
    const res = await fetch('/api/review/fix-error', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ code, language, finding })
    });

    const data = await res.json();
    if (!data.success) {
      showError(data.explanation || 'Could not automatically generate a confident fix.');
      return;
    }

    state.fixedCode = data.fixed_code;
    renderDiffModal(data.diff, data.validation);
    openDiffModal();

  } catch (err) {
    showError(`Error generating fix: ${err.message}`);
  }
}

async function fixAllSafeErrors() {
  if (!state.lastFindings.length) return showInfo('No detected errors to fix.');

  const editor = document.getElementById('codeEditor');
  const code = editor?.value || '';
  const language = document.getElementById('langSelect')?.value || 'Python';

  showInfo('Applying safe corrections across all detected issues…');

  try {
    const res = await fetch('/api/review/fix-all', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ code, language, findings: state.lastFindings })
    });

    const data = await res.json();
    if (!data.success || data.applied_count === 0) {
      showInfo('No safe automated fixes could be applied with high confidence. Review suggested fixes in the panel.');
      return;
    }

    state.fixedCode = data.fixed_code;
    renderDiffModal(data.diff, data.validation);
    openDiffModal();

  } catch (err) {
    showError(`Error applying fixes: ${err.message}`);
  }
}

function openDiffModal() {
  document.getElementById('diffModal')?.classList.remove('hidden');
}

function closeDiffModal() {
  document.getElementById('diffModal')?.classList.add('hidden');
}

function renderDiffModal(diff, validation) {
  const viewer = document.getElementById('diffViewerContent');
  const scoreEl = document.getElementById('diffNewScore');
  const gradeEl = document.getElementById('diffNewGrade');
  const statusEl = document.getElementById('diffSyntaxStatus');

  if (scoreEl) scoreEl.textContent = validation?.score ?? '--';
  if (gradeEl) gradeEl.textContent = validation?.grade ?? '--';
  if (statusEl) {
    statusEl.textContent = validation?.message || 'Validated';
    statusEl.style.color = validation?.is_valid ? '#10b981' : '#ef4444';
  }

  if (!viewer) return;
  viewer.innerHTML = '';

  diff.forEach(item => {
    const div = document.createElement('div');
    div.className = `diff-line ${item.type}`;
    const ln = item.new_line || item.old_line || '';
    const prefix = item.type === 'add' ? '+ ' : item.type === 'remove' ? '- ' : '  ';
    div.innerHTML = `
      <span class="diff-ln">${ln}</span>
      <span class="diff-code">${escHtml(prefix + item.text)}</span>
    `;
    viewer.appendChild(div);
  });
}

function applyDiffChanges() {
  if (!state.fixedCode) return;
  const currentLang = document.getElementById('langSelect')?.value || state.activeLanguage || 'Python';
  setEditorCode(state.fixedCode, currentLang);
  onCodeInput();

  closeDiffModal();
  document.getElementById('undoChangesBtn')?.classList.remove('hidden');
  document.getElementById('compareDiffBtn')?.classList.remove('hidden');

  // Ensure execution button is explicitly enabled and ready
  const execBtn = document.getElementById('execBtn');
  if (execBtn && !state.execution.executionLoading) {
    execBtn.disabled = false;
  }

  showInfo('Corrected code applied to editor! Click "Analyze Code" to refresh line references.');
}

function undoCodeChanges() {
  if (!state.originalCode) return showInfo('No original code stored to revert to.');
  const currentLang = document.getElementById('langSelect')?.value || state.activeLanguage || 'Python';
  setEditorCode(state.originalCode, currentLang);
  onCodeInput();
  document.getElementById('undoChangesBtn')?.classList.add('hidden');
  document.getElementById('compareDiffBtn')?.classList.add('hidden');

  const execBtn = document.getElementById('execBtn');
  if (execBtn && !state.execution.executionLoading) {
    execBtn.disabled = false;
  }

  showInfo('Reverted editor to original code.');
}

function applyFullCorrectedCode() {
  const txt = document.getElementById('correctedCodeText')?.textContent || '';
  if (!txt || txt.startsWith('//')) return showInfo('No full corrected code available.');
  state.fixedCode = txt;
  applyDiffChanges();
}

function copyCorrectedCode() {
  const code = document.getElementById('correctedCodeText')?.textContent || '';
  if (!code || code.startsWith('//')) return showInfo('No corrected code available to copy.');
  navigator.clipboard.writeText(code).then(() => showInfo('Corrected code copied to clipboard!'));
}

async function downloadPDF() {
  if (!state.lastSessionId) return showError('No review session to export.');
  showInfo('Generating PDF report…');
  window.open(`/api/report/${state.lastSessionId}/pdf`, '_blank');
}

/* ================================================================
   SMART DEBUGGING & VERIFICATION MODE
   ================================================================ */

let debugCandidateCode = null;

async function runSmartDebug() {
  const rawCode = getActiveEditorCode() || '';
  const code = rawCode.replace(/\r\n/g, '\n');
  if (!code.trim()) return showError('Please write or paste code in the editor to debug.');
  const language = document.getElementById('langSelect')?.value || 'Python';

  const modal = document.getElementById('smartDebugModal');
  const loading = document.getElementById('debugLoading');
  const container = document.getElementById('debugResultsContainer');
  const applyBtn = document.getElementById('applyDebugFixBtn');

  if (modal) modal.classList.remove('hidden');
  if (loading) loading.classList.remove('hidden');
  if (container) container.innerHTML = '';
  if (applyBtn) applyBtn.classList.add('hidden');
  debugCandidateCode = null;

  try {
    const res = await fetch('/api/review/debug', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ code, language })
    });
    const data = await res.json();
    if (loading) loading.classList.add('hidden');

    if (!data.success) {
      if (container) container.innerHTML = `<div style="color:var(--danger);padding:12px;"><strong>Error:</strong> ${escHtml(data.error || 'Failed to complete smart debug.')}</div>`;
      return;
    }

    const orig = data.original_execution || {};
    const root = data.root_cause || {};
    const cand = data.candidate_fix || {};
    const ver = data.verification || {};
    const comp = data.comparison || {};

    debugCandidateCode = cand.fixed_code;
    if (debugCandidateCode && debugCandidateCode !== code && applyBtn) {
      applyBtn.classList.remove('hidden');
    }

    let diffHtml = '';
    if (cand.diff && cand.diff.length > 0) {
      diffHtml = cand.diff.map(item => {
        const prefix = item.type === 'add' ? '+ ' : item.type === 'remove' ? '- ' : '  ';
        const color = item.type === 'add' ? '#4ade80' : item.type === 'remove' ? '#f87171' : 'var(--text-muted)';
        const bg = item.type === 'add' ? 'rgba(74,222,128,0.1)' : item.type === 'remove' ? 'rgba(248,113,113,0.1)' : 'transparent';
        return `<div style="background:${bg};color:${color};font-family:monospace;font-size:12px;padding:2px 8px;white-space:pre;">${escHtml(prefix + item.text)}</div>`;
      }).join('');
    }

    if (container) {
      container.innerHTML = `
        <div style="display:flex;flex-direction:column;gap:14px;">
          <!-- Step 1: Reproduction -->
          <div style="background:var(--bg3);border:1px solid var(--border);border-radius:8px;padding:12px;">
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
              <strong style="color:${orig.exit_code === 0 ? 'var(--success)' : 'var(--danger)'}">
                ${orig.exit_code === 0 ? '✓ Executed in Sandbox (Exit 0)' : '⚠️ Defect Reproduced in Sandbox (Exit Code ' + orig.exit_code + ')'}
              </strong>
              ${root.line ? `<span class="count-pill">📍 Line ${root.line}${root.column ? ', Col ' + root.column : ''}</span>` : ''}
            </div>
            ${orig.stderr ? `<pre style="background:var(--bg1);color:#f87171;padding:8px;border-radius:4px;font-size:12px;white-space:pre-wrap;max-height:160px;overflow-y:auto;">${escHtml(orig.stderr)}</pre>` : ''}
            ${orig.stdout ? `<div style="margin-top:6px;font-size:12px;color:var(--text-muted);">Stdout: <pre style="background:var(--bg1);padding:6px;border-radius:4px;">${escHtml(orig.stdout)}</pre></div>` : ''}
          </div>

          <!-- Step 2: Root Cause -->
          <div style="background:var(--bg3);border:1px solid var(--border);border-radius:8px;padding:12px;">
            <strong style="color:var(--warning);display:block;margin-bottom:6px;">🔍 Root Cause Isolation</strong>
            ${root.problematic_code ? `<pre style="background:var(--bg1);color:#fcd34d;padding:8px;border-radius:4px;font-size:12.5px;"><code>${escHtml(root.problematic_code)}</code></pre>` : ''}
            <div style="font-size:13px;color:var(--text);margin-top:6px;"><strong>Diagnosis:</strong> ${escHtml(root.why_it_happened || 'Issue detected.')}</div>
          </div>

          <!-- Step 3: Verified Candidate Correction -->
          <div style="background:var(--bg3);border:1px solid var(--border);border-radius:8px;padding:12px;">
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
              <strong style="color:#60a5fa;">💡 Candidate Correction &amp; Code Diff</strong>
              <span class="count-pill" style="background:${ver.verified ? 'rgba(34,197,94,0.15)' : 'rgba(239,68,68,0.15)'};color:${ver.verified ? 'var(--success)' : 'var(--danger)'}">
                ${ver.verified ? '✓ Verified in Sandbox (Clean Exit 0)' : '⚠️ Sandbox Exit: ' + ver.exit_code}
              </span>
            </div>
            <div style="font-size:13px;color:var(--text);margin-bottom:8px;">${escHtml(cand.explanation || 'Correction generated.')}</div>
            ${diffHtml ? `<div style="background:var(--bg1);border:1px solid var(--border);border-radius:4px;max-height:220px;overflow-y:auto;padding:6px;">${diffHtml}</div>` : ''}
          </div>

          <!-- Step 4: Verification Summary -->
          <div style="background:rgba(34,197,94,0.1);border:1px solid rgba(34,197,94,0.3);border-radius:8px;padding:12px;">
            <strong style="color:var(--success);display:block;margin-bottom:4px;">🎯 Before vs. After Execution Result:</strong>
            <div style="font-size:12.5px;color:var(--text-muted);"><span style="color:var(--danger)">Before:</span> ${escHtml(comp.before || 'Defects detected.')}</div>
            <div style="font-size:12.5px;color:var(--success);margin-top:2px;"><span>After:</span> ${escHtml(comp.after || 'Verified cleanly.')}</div>
          </div>
        </div>
      `;
    }
  } catch (err) {
    if (loading) loading.classList.add('hidden');
    if (container) container.innerHTML = `<div style="color:var(--danger);padding:12px;"><strong>Network or server error:</strong> ${escHtml(err.message)}</div>`;
  }
}

function closeSmartDebugModal() {
  document.getElementById('smartDebugModal')?.classList.add('hidden');
}

function applySmartDebugFix() {
  if (!debugCandidateCode) return;
  const currentLang = document.getElementById('langSelect')?.value || state.activeLanguage || 'Python';
  state.originalCode = getActiveEditorCode() || '';
  state.fixedCode = debugCandidateCode;
  setEditorCode(debugCandidateCode, currentLang);
  onCodeInput();
  closeSmartDebugModal();
  document.getElementById('undoChangesBtn')?.classList.remove('hidden');
  document.getElementById('compareDiffBtn')?.classList.remove('hidden');

  const execBtn = document.getElementById('execBtn');
  if (execBtn && !state.execution.executionLoading) {
    execBtn.disabled = false;
  }

  showInfo('Verified fix applied to editor! Ready to run or analyze.');
}

/* ================================================================
   INTERACTIVE VS CODE-STYLE TERMINAL (LIVE STDIN / STDOUT)
   ================================================================ */

async function startInteractiveTerminal() {
  // If an active session is currently running, gracefully stop it so we can start fresh
  if (state.execution.executionLoading && state.execution.executionId) {
    try {
      fetch('/api/terminal/stop', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ execution_id: state.execution.executionId })
      });
    } catch (_) {}
    clearTimeout(state.execution.executionPollTimer);
    state.execution.executionLoading = false;
  }

  const rawCode = getActiveEditorCode() || '';
  const code = rawCode.replace(/\r\n/g, '\n');
  if (!code.trim()) return showError('Please write or paste code in the editor to execute.');

  let language = document.getElementById('langSelect')?.value || 'Python';

  // Automatically synchronize execution language if mismatch banner is displayed
  const mismatchAlert = document.getElementById('languageMismatchAlert');
  if (mismatchAlert && !mismatchAlert.classList.contains('hidden') && state.detectedLanguage && state.detectedLanguage !== language) {
    language = state.detectedLanguage;
    const langSel = document.getElementById('langSelect');
    if (langSel) langSel.value = language;
    dismissMismatchAlert();
    showInfo(`Auto-switched execution language to ${language} based on code syntax.`);
  }

  const isCompiled = ['C', 'C++', 'Java'].includes(language);

  // Initialize fresh execution state
  clearTimeout(state.execution.executionPollTimer);
  state.execution.executionLoading = true;
  state.execution.executionStatus = 'Starting';
  state.execution.executionError = null;
  state.execution.executionId = null;
  state.execution.executionOffset = 0;
  state.execution.executionPollErrorCount = 0;
  state.execution.executionUserScrolledUp = false;

  setExecBtnLoading(true);
  toggleTerminal(true);
  switchTerminalTab('output');

  const termOutput = document.getElementById('terminalOutput');
  const termBadge = document.getElementById('termSandboxBadge');
  const exitBadge = document.getElementById('termExitBadge');
  const termStats = document.getElementById('termStats');
  const stopBtn = document.getElementById('termStopBtn');
  const liveInput = document.getElementById('terminalLiveInput');
  const errorsBlock = document.getElementById('terminalErrors');
  const compBlock = document.getElementById('terminalCompilation');
  const errBadge = document.getElementById('termErrorBadge');

  state.execution.executionRunCount = (state.execution.executionRunCount || 0) + 1;
  const nowStr = new Date().toLocaleTimeString();
  const runHeader = (termOutput && termOutput.textContent.trim())
    ? `\n\n═══════════════════════════════════════════════════════════════════════\n[Execution #${state.execution.executionRunCount} at ${nowStr} — ${language} Sandbox]\n═══════════════════════════════════════════════════════════════════════\n`
    : `[Execution #${state.execution.executionRunCount} at ${nowStr} — ${language} Sandbox]\n`;
  if (termOutput) termOutput.textContent += runHeader;

  if (errorsBlock) errorsBlock.textContent = 'No runtime errors or exceptions detected.';
  if (compBlock) compBlock.textContent = 'No compilation errors. (Compiled or interpreted cleanly)';
  if (errBadge) errBadge.classList.add('hidden');
  if (exitBadge) exitBadge.classList.add('hidden');
  if (termBadge) termBadge.textContent = 'Initializing…';
  if (termStats) termStats.textContent = isCompiled ? 'Compiling…' : 'Starting…';
  if (stopBtn) stopBtn.disabled = false;
  if (liveInput) {
    liveInput.disabled = false;
    liveInput.value = '';
    liveInput.placeholder = 'Type input and press Enter to send to stdin...';
  }

  const detailStat = document.getElementById('detailStatusVal');
  if (detailStat) detailStat.textContent = isCompiled ? 'Compiling source code…' : 'Starting execution…';

  try {
    const res = await fetch('/api/terminal/start', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ code, language })
    });

    const data = await res.json();
    if (!res.ok || !data.success) {
      if (termOutput) termOutput.textContent += `\n❌ Failed to start execution: ${data.error || 'Unknown error'}\n`;
      state.execution.executionLoading = false;
      state.execution.executionStatus = 'Failed to Start';
      setExecBtnLoading(false);
      if (stopBtn) stopBtn.disabled = true;
      if (termStats) termStats.textContent = '❌ Failed to Start';
      return;
    }

    state.execution.executionId = data.execution_id;
    if (termBadge) termBadge.textContent = data.sandbox || 'Sandbox';
    const detailSand = document.getElementById('detailSandboxVal');
    if (detailSand) detailSand.textContent = data.sandbox || 'Sandbox';

    if (data.is_running === false) {
      if (data.message === 'Compilation failed') {
        if (termStats) termStats.textContent = '❌ Compilation Failed (Exit 1)';
        switchTerminalTab('compilation');
      }
      pollTerminalOutput();
      return;
    }

    state.execution.executionStatus = 'Running';
    if (termStats) termStats.textContent = 'Running (Waiting for stdin/stdout)…';
    focusTerminalInput();
    pollTerminalOutput();

  } catch (err) {
    if (termOutput) termOutput.textContent += `\n❌ Communication error: ${err.message}\n`;
    state.execution.executionLoading = false;
    state.execution.executionStatus = 'Error';
    setExecBtnLoading(false);
    if (stopBtn) stopBtn.disabled = true;
  }
}

async function pollTerminalOutput() {
  const execId = state.execution.executionId;
  if (!execId) return;

  try {
    const res = await fetch(`/api/terminal/output?execution_id=${encodeURIComponent(execId)}&offset=${state.execution.executionOffset}&wait=0.5`);
    const data = await res.json();

    // Verify session has not been superseded
    if (state.execution.executionId !== execId) return;

    if (!data.success) {
      if (data.error && state.execution.executionLoading) {
        appendTerminalText(`\n⚠️ ${data.error}\n`);
      }
      finishTerminalExecution(1, 0);
      return;
    }

    if (data.output) {
      appendTerminalText(data.output);
      state.execution.executionOffset = data.next_offset;
      state.execution.executionOutput = (state.execution.executionOutput || '') + data.output;
    }

    // Populate Runtime Errors & Standard Error tabs
    const errorsBlock = document.getElementById('terminalErrors');
    const stderrBlock = document.getElementById('terminalStderr');
    const errBadge = document.getElementById('termErrorBadge');
    if (data.errors && data.errors.trim()) {
      if (errorsBlock) errorsBlock.textContent = data.errors;
      if (errBadge) {
        errBadge.textContent = '!';
        errBadge.classList.remove('hidden');
      }
    }
    if (data.stderr && data.stderr.trim()) {
      if (stderrBlock) stderrBlock.textContent = data.stderr;
    } else if (data.errors && data.errors.trim() && stderrBlock) {
      stderrBlock.textContent = data.errors;
    }

    // Populate Compilation tab
    const compBlock = document.getElementById('terminalCompilation');
    if (compBlock && data.compilation_output) {
      compBlock.textContent = data.compilation_output;
      if (data.compilation_output.includes('error:') || data.compilation_output.includes('fatal error:')) {
        switchTerminalTab('compilation');
      }
    }

    // Populate Execution Details tab
    if (data.sandbox) {
      const el = document.getElementById('detailSandboxVal');
      if (el) el.textContent = data.sandbox;
      const termBadge = document.getElementById('termSandboxBadge');
      if (termBadge) termBadge.textContent = data.sandbox;
    }
    if (data.execution_time_ms !== undefined) {
      const el = document.getElementById('detailExecTimeVal');
      if (el) el.textContent = `${data.execution_time_ms} ms`;
    }

    state.execution.executionPollErrorCount = 0;
    if (data.is_running) {
      state.execution.executionPollTimer = setTimeout(pollTerminalOutput, 80);
    } else {
      finishTerminalExecution(data.exit_code ?? 0, data.execution_time_ms ?? 0);
    }

  } catch (err) {
    if (state.execution.executionId !== execId) return;
    state.execution.executionPollErrorCount = (state.execution.executionPollErrorCount || 0) + 1;
    if (state.execution.executionPollErrorCount > 5) {
      appendTerminalText(`\n❌ Terminal connection lost: ${err.message}\n`);
      finishTerminalExecution(1, 0);
    } else if (state.execution.executionLoading) {
      state.execution.executionPollTimer = setTimeout(pollTerminalOutput, 500);
    }
  }
}

function handleTerminalScroll() {
  const screen = document.getElementById('terminalScreen');
  if (!screen) return;
  const isNearBottom = (screen.scrollHeight - screen.scrollTop - screen.clientHeight) < 45;
  state.terminalUserScrolledUp = !isNearBottom;
}

function appendTerminalText(text) {
  const termOutput = document.getElementById('terminalOutput');
  const screen = document.getElementById('terminalScreen');
  if (termOutput) {
    termOutput.textContent += text;
  }
  // Smart auto-scroll: only scroll down if user has not scrolled up to read history
  if (screen && !state.terminalUserScrolledUp) {
    screen.scrollTop = screen.scrollHeight;
  }
}

function handleTerminalInputKey(e) {
  if (e.key === 'Enter') {
    e.preventDefault();
    sendTerminalLineInput();
  }
}

async function sendTerminalLineInput() {
  if (!state.isTerminalRunning || !state.activeTerminalExecutionId) {
    showInfo('No active program waiting for input.');
    return;
  }

  const liveInput = document.getElementById('terminalLiveInput');
  if (!liveInput) return;

  const val = liveInput.value;
  liveInput.value = '';

  try {
    const res = await fetch('/api/terminal/input', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        execution_id: state.activeTerminalExecutionId,
        input: val
      })
    });

    const data = await res.json();
    if (!data.success) {
      appendTerminalText(`\n⚠️ Failed to send input: ${data.error}\n`);
    }

    focusTerminalInput();
  } catch (err) {
    appendTerminalText(`\n⚠️ Input delivery error: ${err.message}\n`);
  }
}

async function stopTerminalExecution() {
  if (!state.activeTerminalExecutionId) return;

  appendTerminalText('\n⏹ Stopping execution by user request…\n');

  try {
    await fetch('/api/terminal/stop', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ execution_id: state.activeTerminalExecutionId })
    });
  } catch (err) {
    // Ignore error on abort
  } finally {
    finishTerminalExecution(130, 0);
  }
}

function finishTerminalExecution(exitCode, execTimeMs = 0) {
  state.execution.executionLoading = false;
  state.execution.executionStatus = exitCode === 0 ? 'Completed' : 'Failed';
  clearTimeout(state.execution.executionPollTimer);
  setExecBtnLoading(false);

  const stopBtn = document.getElementById('termStopBtn');
  const stats = document.getElementById('termStats');
  const liveInput = document.getElementById('terminalLiveInput');
  const exitBadge = document.getElementById('termExitBadge');
  const detailExit = document.getElementById('detailExitCodeVal');
  const detailStatus = document.getElementById('detailStatusVal');
  const compText = document.getElementById('terminalCompilation')?.textContent || '';

  if (stopBtn) stopBtn.disabled = true;

  const isCompilationErr = exitCode !== 0 && (compText.includes('error:') || compText.includes('fatal error:') || compText.includes('Compilation Failed'));
  if (stats) {
    if (isCompilationErr) {
      stats.textContent = `❌ Compilation Failed (Exit ${exitCode})`;
    } else if (exitCode === 0) {
      stats.textContent = `✓ Completed (Exit 0, ${execTimeMs} ms)`;
    } else {
      stats.textContent = `❌ Failed (Exit ${exitCode}, ${execTimeMs} ms)`;
    }
  }
  if (detailStatus) detailStatus.textContent = exitCode === 0 ? `Completed (Exit 0, ${execTimeMs} ms)` : `Failed (Exit ${exitCode}, ${execTimeMs} ms)`;
  if (detailExit) detailExit.textContent = `${exitCode} (${exitCode === 0 ? 'Success' : 'Error'})`;

  if (exitBadge) {
    exitBadge.textContent = `Exit ${exitCode}`;
    exitBadge.className = `term-badge term-exit-badge ${exitCode === 0 ? '' : 'err'}`;
    exitBadge.classList.remove('hidden');
  }

  if (liveInput) {
    liveInput.disabled = true;
    liveInput.placeholder = '(Process completed. Click "Run Code" to start again)';
  }

  // Record execution in history
  state.executionHistory = state.executionHistory || [];
  state.executionHistory.unshift({
    runNumber: state.execution.executionRunCount || 1,
    time: new Date().toLocaleTimeString(),
    language: document.getElementById('langSelect')?.value || 'Python',
    exitCode: exitCode,
    execTimeMs: execTimeMs
  });
  renderExecutionHistory();
  updateJumpNavButtons();

  // Explicitly ensure Run Code button is enabled and ready for subsequent runs
  const execBtn = document.getElementById('execBtn');
  if (execBtn) execBtn.disabled = false;
}

function renderExecutionHistory() {
  const countEl = document.getElementById('execHistoryCount');
  const tbody = document.getElementById('execHistoryTableBody');
  const history = state.executionHistory || [];

  if (countEl) countEl.textContent = `${history.length} run${history.length === 1 ? '' : 's'}`;
  if (!tbody) return;

  if (history.length === 0) {
    tbody.innerHTML = '<tr><td colspan="5" style="padding:10px;text-align:center;color:var(--text-muted);">No runs recorded yet in this workspace.</td></tr>';
    return;
  }

  tbody.innerHTML = history.map(h => `
    <tr style="border-bottom:1px solid var(--border);">
      <td style="padding:6px 10px;font-weight:700;">#${h.runNumber}</td>
      <td style="padding:6px 10px;color:var(--text-muted);">${escHtml(h.time)}</td>
      <td style="padding:6px 10px;">${escHtml(h.language)}</td>
      <td style="padding:6px 10px;"><span style="color:${h.exitCode === 0 ? 'var(--success)' : 'var(--danger)'};font-weight:700;">Exit ${h.exitCode}</span></td>
      <td style="padding:6px 10px;color:var(--text-muted);">${h.execTimeMs} ms</td>
    </tr>
  `).join('');
}

function clearTerminalOutput() {
  const termOutput = document.getElementById('terminalOutput');
  const errorsBlock = document.getElementById('terminalErrors');
  const stderrBlock = document.getElementById('terminalStderr');
  const compBlock = document.getElementById('terminalCompilation');
  const errBadge = document.getElementById('termErrorBadge');
  const exitBadge = document.getElementById('termExitBadge');

  if (termOutput) termOutput.textContent = '';
  if (errorsBlock) errorsBlock.textContent = 'No runtime errors or exceptions detected.';
  if (stderrBlock) stderrBlock.textContent = 'No standard error (stderr) output recorded.';
  if (compBlock) compBlock.textContent = 'No compilation errors. (Compiled or interpreted cleanly)';
  if (errBadge) errBadge.classList.add('hidden');
  if (exitBadge) exitBadge.classList.add('hidden');
  state.terminalOffset = 0;
  state.terminalRunCount = 0;
  state.executionHistory = [];
  renderExecutionHistory();
  showInfo('Terminal output and run history cleared.');
}

function copyTerminalOutput() {
  const text = document.getElementById('terminalOutput')?.textContent || '';
  if (!text) return showInfo('Terminal is empty. Nothing to copy.');
  navigator.clipboard.writeText(text).then(() => {
    showInfo('Complete terminal output copied to clipboard!');
  }).catch(() => {
    showError('Clipboard copy permission denied.');
  });
}

function downloadTerminalOutput() {
  const text = document.getElementById('terminalOutput')?.textContent || '';
  if (!text) return showInfo('Terminal is empty. Nothing to download.');
  const blob = new Blob([text], { type: 'text/plain;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `terminal_output_${new Date().toISOString().replace(/[:.]/g, '-')}.txt`;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
  showInfo('Terminal output log downloaded!');
}

function switchTerminalTab(tabName) {
  if (tabName === 'errors') tabName = 'runtime-errors';
  state.activeTerminalTab = tabName;
  document.querySelectorAll('.term-nav-tab').forEach(t => {
    const target = t.getAttribute('data-tab');
    const isTarget = target === tabName || (tabName === 'runtime-errors' && target === 'errors');
    t.classList.toggle('active', isTarget);
  });
  document.querySelectorAll('.terminal-tab-pane').forEach(p => {
    const isTarget = p.id === `tabPane-${tabName}` || (tabName === 'runtime-errors' && (p.id === 'tabPane-runtime-errors' || p.id === 'tabPane-errors'));
    p.classList.toggle('hidden', !isTarget);
    p.classList.toggle('active', isTarget);
  });
  if (tabName === 'output') {
    focusTerminalInput();
  }
}

function toggleTerminalCollapse() {
  const container = document.getElementById('terminalSection');
  const btn = document.getElementById('termCollapseBtn');
  if (!container) return;
  const isCollapsed = container.classList.toggle('collapsed');
  if (isCollapsed) {
    container.classList.remove('expanded');
    container.classList.remove('fullscreen');
  }
  if (btn) {
    btn.textContent = isCollapsed ? '➕ Expand' : '➖ Collapse';
    btn.title = isCollapsed ? 'Expand terminal body' : 'Collapse terminal body';
  }
}

function toggleTerminalFullscreen() {
  const container = document.getElementById('terminalSection');
  const btn = document.getElementById('termFullscreenBtn');
  if (!container) return;
  const isFullscreen = container.classList.toggle('fullscreen');
  if (isFullscreen) {
    container.classList.remove('collapsed');
    container.classList.remove('expanded');
  }
  if (btn) {
    btn.textContent = isFullscreen ? '🗗 Exit Fullscreen' : '🖥 Fullscreen';
    btn.title = isFullscreen ? 'Exit fullscreen mode' : 'Toggle full-screen view';
  }
}

function toggleTerminalExpand() {
  const container = document.getElementById('terminalSection');
  const btn = document.getElementById('termExpandBtn');
  if (!container) return;
  const isExpanded = container.classList.toggle('expanded');
  if (isExpanded) {
    container.classList.remove('collapsed');
    container.classList.remove('fullscreen');
  }
  if (btn) {
    btn.textContent = isExpanded ? '🗗 Restore' : '⛶ Expand';
    btn.title = isExpanded ? 'Restore default terminal height' : 'Expand terminal to full workspace';
  }
}

function initTerminalResize() {
  const handle = document.getElementById('termResizeHandle');
  const screen = document.getElementById('terminalScreen');
  if (!handle || !screen) return;

  let startY = 0;
  let startH = 380;
  let isResizing = false;

  handle.addEventListener('mousedown', (e) => {
    isResizing = true;
    startY = e.clientY;
    startH = screen.clientHeight;
    handle.classList.add('resizing');
    document.body.style.cursor = 'ns-resize';
    document.body.style.userSelect = 'none';

    function onMouseMove(e) {
      if (!isResizing) return;
      const dy = startY - e.clientY; // dragging up increases height
      const maxH = Math.round(window.innerHeight * 0.85);
      const newH = Math.min(maxH, Math.max(240, startH + dy));
      screen.style.height = `${newH}px`;
      document.querySelectorAll('.terminal-pane-content').forEach(el => {
        el.style.height = `${newH}px`;
      });
    }

    function onMouseUp() {
      if (!isResizing) return;
      isResizing = false;
      handle.classList.remove('resizing');
      document.body.style.cursor = '';
      document.body.style.userSelect = '';
      window.removeEventListener('mousemove', onMouseMove);
      window.removeEventListener('mouseup', onMouseUp);
    }

    window.addEventListener('mousemove', onMouseMove);
    window.addEventListener('mouseup', onMouseUp);
  });
}

async function runPreloadedBatchExecution() {
  const code = (document.getElementById('codeEditor')?.value || '').trim();
  if (!code) return showError('Please write code in the editor.');
  const language = document.getElementById('langSelect')?.value || 'Python';
  const stdin = document.getElementById('preloadedStdinInput')?.value || '';
  const resultArea = document.getElementById('testcaseResultsArea');

  if (resultArea) resultArea.textContent = '⏳ Executing batch in isolated sandbox with preloaded stdin…';

  try {
    const res = await fetch('/api/compilers/execute', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ code, language, stdin, timeout: 15 })
    });
    const data = await res.json();
    if (resultArea) {
      if (data.success && data.result) {
        resultArea.textContent = `✓ Execution Succeeded (${data.result.execution_time_ms} ms):\n\n[STDOUT]:\n${data.result.stdout || '(no stdout)'}\n\n[STDERR]:\n${data.result.stderr || '(no stderr)'}\n\n[EXIT CODE]: ${data.result.exit_code}`;
      } else {
        resultArea.textContent = `❌ Execution Failed:\n\n${data.result?.stderr || data.error || 'Unknown error'}\n\n[EXIT CODE]: ${data.result?.exit_code || 1}`;
      }
    }

    // Also mirror to main output stream and execution history
    state.terminalRunCount = (state.terminalRunCount || 0) + 1;
    const nowStr = new Date().toLocaleTimeString();
    const batchOut = (data.success && data.result) ? data.result.stdout : (data.result?.stderr || data.error || '');
    const exitCode = data.result?.exit_code ?? (data.success ? 0 : 1);
    const execTime = data.result?.execution_time_ms ?? 0;

    const termOutput = document.getElementById('terminalOutput');
    if (termOutput) {
      const runHeader = termOutput.textContent.trim()
        ? `\n\n═══════════════════════════════════════════════════════════════════════\n[Batch Execution #${state.terminalRunCount} at ${nowStr} — ${language} Sandbox (Mode A)]\n═══════════════════════════════════════════════════════════════════════\n`
        : `[Batch Execution #${state.terminalRunCount} at ${nowStr} — ${language} Sandbox (Mode A)]\n`;
      termOutput.textContent += runHeader + (batchOut ? `${batchOut}\n` : '(no output)\n') + `Process finished with exit code ${exitCode}\n`;
    }

    state.executionHistory = state.executionHistory || [];
    state.executionHistory.unshift({
      runNumber: state.terminalRunCount,
      time: nowStr,
      language: `${language} (Batch)`,
      exitCode: exitCode,
      execTimeMs: execTime
    });
    renderExecutionHistory();
  } catch (err) {
    if (resultArea) resultArea.textContent = `❌ Batch Execution Network Error: ${err.message}`;
  }
}

function focusTerminalInput() {
  const input = document.getElementById('terminalLiveInput');
  if (input && !input.disabled) {
    input.focus();
  }
}

function setExecBtnLoading(isLoading) {
  state.execution.executionLoading = isLoading;
  const btn = document.getElementById('execBtn');
  const icon = document.getElementById('execBtnIcon');
  const text = document.getElementById('execBtnText');

  if (!btn) return;
  btn.disabled = isLoading;
  if (isLoading) {
    if (icon) icon.textContent = '⏳';
    if (text) text.textContent = 'Running…';
  } else {
    if (icon) icon.textContent = '⚡';
    if (text) text.textContent = 'Run Code';
  }
}

function ensureTerminalInView(workspace, term, smoothScroll = true) {
  if (!term) return;
  term.classList.remove('hidden');
  term.classList.remove('collapsed');
  setTimeout(() => {
    term.scrollIntoView({ behavior: smoothScroll ? 'smooth' : 'auto', block: 'nearest' });
    focusTerminalInput();
  }, 35);
}

function toggleTerminal(show, smoothScroll = true) {
  const term = document.getElementById('terminalSection');
  if (!term) return;
  const workspace = document.querySelector('.workspace-clean');

  if (show === undefined) {
    const isHidden = term.classList.toggle('hidden');
    if (!isHidden) {
      term.classList.remove('collapsed');
      ensureTerminalInView(workspace, term, smoothScroll);
      focusTerminalInput();
    }
  } else if (show) {
    term.classList.remove('hidden');
    term.classList.remove('collapsed');
    ensureTerminalInView(workspace, term, smoothScroll);
    focusTerminalInput();
  } else {
    term.classList.add('hidden');
  }
  updateJumpNavButtons();
}

function jumpToReviewReport() {
  const container = document.getElementById('reviewResultsContainer');
  const workspace = document.querySelector('.workspace-clean');
  if (container && !container.classList.contains('hidden')) {
    setTimeout(() => {
      if (workspace) {
        workspace.scrollTo({ top: Math.max(0, container.offsetTop - 14), behavior: 'smooth' });
      } else {
        container.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }
    }, 25);
  }
}

function jumpToTerminal() {
  const term = document.getElementById('terminalSection');
  const workspace = document.querySelector('.workspace-clean');
  if (term) {
    term.classList.remove('hidden');
    term.classList.remove('collapsed');
    ensureTerminalInView(workspace, term, true);
    focusTerminalInput();
  }
}

function updateJumpNavButtons() {
  const term = document.getElementById('terminalSection');
  const results = document.getElementById('reviewResultsContainer');
  const termJump = document.getElementById('jumpToReportBtn');
  const reportJump = document.getElementById('jumpToTerminalBtn');

  const termVisible = term && !term.classList.contains('hidden');
  const resultsVisible = results && !results.classList.contains('hidden');

  if (termJump) termJump.classList.toggle('hidden', !(termVisible && resultsVisible));
  if (reportJump) reportJump.classList.toggle('hidden', !(termVisible && resultsVisible));
}

/* ================================================================
   COMPILER REGISTRY & STATUS MODAL
   ================================================================ */

function openCompilersModal() {
  document.getElementById('compilersModal')?.classList.remove('hidden');
  checkAllCompilers(false);
}

function closeCompilersModal() {
  document.getElementById('compilersModal')?.classList.add('hidden');
}

async function checkAllCompilers(forceRefresh = false) {
  const tbody = document.getElementById('compilersTableBody');
  const badge = document.getElementById('dockerStatusBadge');
  const desc = document.getElementById('dockerStatusDesc');
  const instructionsBox = document.getElementById('dockerInstructionsBox');

  if (badge) badge.textContent = 'Probing…';

  try {
    const url = `/api/compilers/status${forceRefresh ? '?refresh=true' : ''}`;
    const res = await fetch(url);
    const data = await res.json();
    const d = data.data || {};

    const docker = d.docker || {};
    if (badge) {
      if (docker.daemon_running) {
        badge.textContent = 'Daemon Running';
        badge.className = 'count-pill sev-low';
      } else if (docker.installed) {
        badge.textContent = 'Daemon Stopped';
        badge.className = 'count-pill sev-high';
      } else {
        badge.textContent = 'Not Installed';
        badge.className = 'count-pill sev-critical';
      }
    }

    if (desc) {
      desc.textContent = docker.daemon_message || (docker.daemon_running ? 'Docker is active for secure sandbox execution.' : 'Docker is unavailable.');
    }

    if (instructionsBox) {
      const instructions = d.setup_instructions || [];
      if (instructions.length) {
        instructionsBox.innerHTML = `<strong>Setup Instructions:</strong><br>${instructions.join('<br>')}`;
        instructionsBox.classList.remove('hidden');
      } else {
        instructionsBox.classList.add('hidden');
      }
    }

    if (tbody && d.languages) {
      tbody.innerHTML = '';
      Object.values(d.languages).forEach(lang => {
        const tr = document.createElement('tr');
        const pillClass = lang.available ? 'status-pill-avail' : 'status-pill-unavail';
        tr.innerHTML = `
          <td><strong>${escHtml(lang.language)}</strong></td>
          <td>${escHtml(lang.compiler_name)}</td>
          <td><span class="${pillClass}">${escHtml(lang.status)}</span></td>
          <td>${escHtml(lang.environment)}</td>
          <td style="font-family:var(--font-mono);font-size:12px;color:var(--text-dim)">${escHtml(lang.version)}</td>
        `;
        tbody.appendChild(tr);
      });
    }

  } catch (err) {
    if (desc) desc.textContent = `Error querying compilers: ${err.message}`;
  }
}

/* ================================================================
   GEMINI AI HEALTH & KEY CONFIGURATION
   ================================================================ */

async function checkGeminiHealth() {
  try {
    const res = await fetch('/health');
    const data = await res.json();

    const serverVal = document.getElementById('serverStatusVal');
    const configVal = document.getElementById('geminiConfigVal');
    const configDot = document.getElementById('geminiConfigDot');
    const missingBanner = document.getElementById('chatApiKeyMissingBanner');

    if (serverVal) serverVal.textContent = data.flask_server || 'Online';

    const isConfigured = data.gemini_configuration === 'Configured';
    if (configVal) configVal.textContent = isConfigured ? (data.gemini_connection || 'Configured') : 'Missing';

    if (configDot) {
      configDot.className = `status-indicator-dot ${isConfigured ? 'green' : 'red'}`;
    }

    if (missingBanner) {
      if (!isConfigured) {
        missingBanner.classList.remove('hidden');
      } else {
        missingBanner.classList.add('hidden');
      }
    }
  } catch (err) {
    console.warn('[App] Health check failed:', err);
  }
}

function openKeyModal() {
  document.getElementById('keyConfigModal')?.classList.remove('hidden');
  const resMsg = document.getElementById('keySaveResult');
  if (resMsg) resMsg.className = 'key-result-msg hidden';
  document.getElementById('apiKeyInput')?.focus();
}

function closeKeyModal() {
  document.getElementById('keyConfigModal')?.classList.add('hidden');
}

async function saveGeminiKey() {
  const input = document.getElementById('apiKeyInput');
  const key = (input?.value || '').trim();
  const resMsg = document.getElementById('keySaveResult');
  const saveBtn = document.getElementById('saveKeyBtn');

  if (!key) return showError('Please paste your Gemini API key.');

  if (saveBtn) saveBtn.disabled = true;
  if (resMsg) {
    resMsg.textContent = 'Testing connection with Google Gemini API…';
    resMsg.className = 'key-result-msg';
  }

  try {
    const res = await fetch('/api/chat/configure-key', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ api_key: key })
    });

    const data = await res.json();
    if (data.success) {
      if (resMsg) {
        resMsg.textContent = '✅ Connected successfully! GEMINI_API_KEY saved to .env.';
        resMsg.className = 'key-result-msg success';
      }
      showInfo('Gemini AI connected successfully!');
      checkGeminiHealth();
      setTimeout(closeKeyModal, 1500);
    } else {
      if (resMsg) {
        resMsg.textContent = `❌ ${data.error || 'Connection failed.'}`;
        resMsg.className = 'key-result-msg error';
      }
    }
  } catch (err) {
    if (resMsg) {
      resMsg.textContent = `Network error: ${err.message}`;
      resMsg.className = 'key-result-msg error';
    }
  } finally {
    if (saveBtn) saveBtn.disabled = false;
  }
}

/* ================================================================
   AI CHAT ASSISTANT (GEMINI INTEGRATION WITH ABORT, HISTORY, COPY)
   ================================================================ */

function handleChatKey(e) {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault();
    sendChatMessage();
  }
}

function getActiveEditorCode() {
  if (window.monacoEditor && typeof window.monacoEditor.getValue === 'function') {
    return window.monacoEditor.getValue();
  }
  const ed = document.getElementById('codeEditor');
  return ed ? ed.value : '';
}

function setChatLiveStatus(statusText, dotClass) {
  const statusEl = document.getElementById('chatLiveStatusVal');
  const dotEl = document.getElementById('chatLiveStatusDot');
  if (statusEl) statusEl.textContent = statusText;
  if (dotEl) {
    dotEl.className = 'status-indicator-dot ' + (dotClass || '');
  }
}

function handleChatScroll() {
  const container = document.getElementById('chatMessages');
  if (!container) return;
  const isNearBottom = (container.scrollHeight - container.scrollTop - container.clientHeight) < 40;
  state.chatUserScrolledUp = !isNearBottom;
}

async function sendChatMessage() {
  if (state.isSendingChat) return;

  const input = document.getElementById('chatInput');
  if (!input) return;

  const msg = input.value.trim();
  if (!msg) return;

  const rawCode = getActiveEditorCode() || '';
  const code = rawCode.trim() ? rawCode.replace(/\r\n/g, '\n') : '';
  const language = document.getElementById('langSelect')?.value || 'Python';

  state.isSendingChat = true;
  state.lastUserMessage = msg;
  setChatSendLoading(true);
  input.value = '';

  appendChatMsg('user', msg);
  state.chatHistory.push({ role: 'user', content: msg });

  setChatLiveStatus('Connecting…', 'pulse-yellow');
  const thinkingEl = appendThinking();

  const typingInd = document.getElementById('chatTypingIndicator');
  const typingText = document.getElementById('chatTypingText');
  if (typingInd) typingInd.style.removeProperty('display');
  if (typingText) typingText.textContent = 'Connecting to Gemini…';
  document.getElementById('chatStopBtn')?.classList.remove('hidden');
  document.getElementById('chatRetryBtn')?.classList.add('hidden');

  state.chatAbortController = new AbortController();

  try {
    if (typingText) typingText.textContent = 'Generating response…';
    setChatLiveStatus('Generating…', 'pulse-blue');

    const res = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      signal: state.chatAbortController.signal,
      body: JSON.stringify({
        message: msg,
        code: code,
        language: language,
        history: state.chatHistory.slice(0, -1)
      })
    });

    const responseText = await res.text();
    let data;
    try {
      data = JSON.parse(responseText);
    } catch (parseErr) {
      throw new Error(`Server returned HTTP ${res.status} (${res.statusText || 'Error'}): ${responseText.slice(0, 180)}`);
    }

    thinkingEl.remove();

    if (res.ok && data.success) {
      setChatLiveStatus('Response received', 'green');
      const answer = data.response || data.reply || '';
      appendChatMsg('ai', answer);
      state.chatHistory.push({ role: 'assistant', content: answer });
      if (state.chatHistory.length > 20) state.chatHistory = state.chatHistory.slice(-16);
      document.getElementById('chatRetryBtn')?.classList.add('hidden');
    } else {
      setChatLiveStatus('Connection failed', 'red');
      document.getElementById('chatRetryBtn')?.classList.remove('hidden');

      if (data.code === 'API_KEY_MISSING') {
        appendChatMsg('ai', `⚠️ **Gemini API key is not configured on the server.**\n\nPlease click **Configure Key** above or set \`GEMINI_API_KEY\` in your \`.env\` file to activate the AI assistant.`, true);
        openKeyModal();
      } else if (data.code === 'INVALID_API_KEY') {
        appendChatMsg('ai', `⚠️ **Invalid API Key:** ${data.error || 'The Gemini API key is unauthorized.'}\n\nPlease update your API key via the **⚙️ Key** button above.`, true);
        openKeyModal();
      } else {
        appendChatMsg('ai', `⚠️ **AI Service Error (${res.status}):** ${data.error || 'The AI assistant was unable to process your request.'}`, true);
      }
    }
  } catch (err) {
    thinkingEl.remove();
    document.getElementById('chatRetryBtn')?.classList.remove('hidden');

    if (err.name === 'AbortError') {
      setChatLiveStatus('Stopped', 'yellow');
      appendChatMsg('ai', '⏹ Response generation stopped.');
    } else {
      setChatLiveStatus('Connection failed', 'red');
      appendChatMsg('ai', `⚠️ **Communication Error:** ${err.message}\n\nPlease check that the server is online and your internet connection is active.`, true);
    }
  } finally {
    state.isSendingChat = false;
    state.chatAbortController = null;
    setChatSendLoading(false);
    document.getElementById('chatTypingIndicator')?.style.setProperty('display', 'none');
    document.getElementById('chatStopBtn')?.classList.add('hidden');
    input.focus();
  }
}

function stopChatGeneration() {
  if (state.chatAbortController) {
    state.chatAbortController.abort();
    showInfo('Stopped AI generation.');
  }
}

function clearChatConversation() {
  state.chatHistory = [];
  const container = document.getElementById('chatMessages');
  if (container) {
    container.innerHTML = `
      <div class="chat-msg ai">
        <div class="chat-avatar">🤖</div>
        <div class="chat-bubble">
          <p>Conversation cleared. How can I assist you with your code?</p>
        </div>
      </div>
    `;
  }
  document.getElementById('chatRetryBtn')?.classList.add('hidden');
  setChatLiveStatus('Connected', 'green');
  showInfo('Chat conversation cleared.');
}

function retryLastChatMessage() {
  if (!state.lastUserMessage) return;
  const input = document.getElementById('chatInput');
  if (input) {
    input.value = state.lastUserMessage;
    sendChatMessage();
  }
}

function setChatSendLoading(isLoading) {
  const btn = document.getElementById('chatSendBtn');
  if (btn) btn.disabled = isLoading;
}

function appendChatMsg(role, text, isError = false) {
  const container = document.getElementById('chatMessages');
  if (!container) return;

  const div = document.createElement('div');
  div.className = `chat-msg ${role} ${isError ? 'error-bubble' : ''}`;
  const avatar = role === 'user' ? '👤' : (isError ? '⚠️' : '🤖');

  let renderedContent;
  if (role === 'ai' && typeof window.marked !== 'undefined') {
    try {
      renderedContent = window.marked.parse(text);
    } catch (e) {
      renderedContent = `<p>${escHtml(text)}</p>`;
    }
  } else {
    renderedContent = `<p style="white-space:pre-wrap">${escHtml(text)}</p>`;
  }

  const actionsHtml = role === 'ai' ? `
    <div class="chat-msg-actions">
      <button class="msg-action-btn" onclick="copyMsgText(this)" title="Copy message">📋 Copy</button>
      ${isError ? '<button class="msg-action-btn retry" onclick="retryLastChatMessage()" title="Retry message">🔄 Retry</button>' : ''}
    </div>
  ` : `
    <div class="chat-msg-actions">
      <button class="msg-action-btn" onclick="retryLastChatMessage()" title="Retry prompt">🔄 Retry</button>
    </div>
  `;

  div.innerHTML = `
    <div class="chat-avatar">${avatar}</div>
    <div class="chat-bubble">
      ${renderedContent}
      ${actionsHtml}
    </div>
  `;
  container.appendChild(div);
  // Auto-scroll only if user is not reading older messages
  if (!state.chatUserScrolledUp) {
    container.scrollTop = container.scrollHeight;
  }
  return div;
}

function copyMsgText(btn) {
  const bubble = btn.closest('.chat-bubble');
  const text = bubble ? bubble.innerText.replace(/📋 Copy|🔄 Retry/g, '').trim() : '';
  if (text) {
    navigator.clipboard.writeText(text).then(() => showInfo('Message copied to clipboard!'));
  }
}

function appendThinking() {
  const container = document.getElementById('chatMessages');
  const div = document.createElement('div');
  div.className = 'chat-msg ai';
  div.innerHTML = `
    <div class="chat-avatar">🤖</div>
    <div class="chat-bubble">
      <div class="chat-thinking"><span></span><span></span><span></span></div>
    </div>
  `;
  container.appendChild(div);
  if (!state.chatUserScrolledUp) {
    container.scrollTop = container.scrollHeight;
  }
  return div;
}

/* ================================================================
   REVIEW HISTORY
   ================================================================ */
async function loadHistory() {
  const list = document.getElementById('historyList');
  if (!list) return;

  try {
    const res = await fetch('/api/review/history');
    if (!res.ok) return;
    const data = await res.json();
    list.innerHTML = '';

    if (!data.history?.length) {
      list.innerHTML = '<div class="history-loading">No reviews yet.</div>';
      return;
    }

    data.history.forEach(item => {
      const el = document.createElement('div');
      el.className = 'history-item';
      el.innerHTML = `
        <span class="hist-icon">📄</span>
        <span class="hist-text" title="${escHtml(item.title)}">${escHtml(item.summary || item.title)}</span>
        <button class="hist-del" title="Delete" onclick="deleteSession(event, ${item.id})">🗑</button>
      `;
      el.addEventListener('click', (e) => {
        if (e.target.closest('.hist-del')) return;
        loadSession(item.id);
      });
      list.appendChild(el);
    });
  } catch (err) {
    list.innerHTML = '<div class="history-loading">Could not load history.</div>';
  }
}

async function loadSession(sessionId) {
  closeSidebar();
  try {
    const res = await fetch(`/api/review/${sessionId}`);
    const data = await res.json();
    if (!data.success) return showError('Could not load session.');

    const s = data.session;
    const sel = document.getElementById('langSelect');
    if (sel && s.language) {
      sel.value = s.language;
      state.activeLanguage = s.language;
    }
    if (s.code_snippet) {
      setEditorCode(s.code_snippet, s.language || sel?.value || 'Python');
    }

    state.lastSessionId = s.id;
    state.originalCode = s.code_snippet || '';
    state.lastFindings = s.result?.errors_found || [];

    document.getElementById('reviewResultsContainer')?.classList.remove('hidden');
    renderReviewReport(s.result, s.language);
    document.getElementById('downloadPdfBtn')?.style.removeProperty('display');
  } catch (err) {
    showError('Network error loading review session.');
  }
}

async function deleteSession(e, sessionId) {
  e.stopPropagation();
  if (!confirm('Delete this review session?')) return;
  try {
    await fetch(`/api/review/${sessionId}`, { method: 'DELETE' });
    loadHistory();
    showInfo('Review deleted.');
  } catch (err) {
    showError('Failed to delete review.');
  }
}

/* ================================================================
   NOTIFICATIONS & UTILITY
   ================================================================ */
function showError(errData) {
  if (typeof errData === 'object' && errData !== null) {
    const details = errData.error_details || {};
    const title = errData.error || errData.message || 'Operation Failed';
    const what = details.what_happened || title;
    const why = details.why_it_happened ? `<div style="margin-top:3px;"><strong>Why:</strong> ${escHtml(details.why_it_happened)}</div>` : '';
    const probType = details.problem_type ? `<span class="count-pill" style="font-size:10px;text-transform:uppercase;background:var(--bg3);">${details.problem_type === 'code_problem' ? '⚠️ Code Problem' : '⚙️ System Problem'}</span>` : '';
    const action = details.suggested_action ? `<div style="margin-top:4px;color:var(--text);font-weight:600;"><strong>Action:</strong> ${escHtml(details.suggested_action)}</div>` : '';

    const html = `
      <div style="font-size:13px;line-height:1.4;">
        <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:4px;gap:8px;">
          <strong>❌ ${escHtml(title)}</strong>
          ${probType}
        </div>
        <div><strong>What happened:</strong> ${escHtml(what)}</div>
        ${why}
        ${action}
      </div>
    `;
    showFlash(html, 'error', true);
  } else {
    showFlash(errData, 'error', false);
  }
}
function showInfo(msg)  { showFlash(msg, 'info', false); }

function showFlash(msg, type, isHtml = false) {
  const container = document.querySelector('.flash-container') || (() => {
    const el = document.createElement('div');
    el.className = 'flash-container';
    document.body.appendChild(el);
    return el;
  })();
  const alert = document.createElement('div');
  alert.className = `alert alert-${type}`;
  alert.innerHTML = `${isHtml ? msg : escHtml(msg)} <button class="alert-close" onclick="this.parentElement.remove()">×</button>`;
  container.appendChild(alert);
  setTimeout(() => alert.remove(), 7000);
}

function escHtml(str) {
  return String(str ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function preventDoubleSubmit() {
  document.querySelectorAll('form').forEach(form => {
    form.addEventListener('submit', () => {
      const btn = form.querySelector('[type="submit"]');
      if (btn) { btn.disabled = true; setTimeout(() => { btn.disabled = false; }, 5000); }
    });
  });
}

// Global window exposure for HTML onclick handlers
window.runAnalyzeCode = runAnalyzeCode;
window.startInteractiveTerminal = startInteractiveTerminal;
window.stopTerminalExecution = stopTerminalExecution;
window.sendTerminalLineInput = sendTerminalLineInput;
window.runPreloadedBatchExecution = runPreloadedBatchExecution;
window.switchTerminalTab = switchTerminalTab;
window.clearTerminalOutput = clearTerminalOutput;
window.copyTerminalOutput = copyTerminalOutput;
window.downloadTerminalOutput = downloadTerminalOutput;
window.toggleTerminalExpand = toggleTerminalExpand;
window.toggleTerminalCollapse = toggleTerminalCollapse;
window.toggleTerminalFullscreen = toggleTerminalFullscreen;
window.toggleTerminal = toggleTerminal;
window.jumpToReviewReport = jumpToReviewReport;
window.jumpToTerminal = jumpToTerminal;
window.focusTerminalInput = focusTerminalInput;
window.handleTerminalInputKey = handleTerminalInputKey;
window.handleTerminalScroll = handleTerminalScroll;
window.sendChatMessage = sendChatMessage;
window.openChatDrawer = openChatDrawer;
window.toggleChatPanel = toggleChatPanel;
window.openChatWithCurrentCode = openChatWithCurrentCode;
window.clearChatConversation = clearChatConversation;
window.stopChatGeneration = stopChatGeneration;
window.retryLastChatMessage = retryLastChatMessage;
window.handleChatKey = handleChatKey;
window.handleChatScroll = handleChatScroll;
window.openKeyModal = openKeyModal;
window.closeKeyModal = closeKeyModal;
window.saveGeminiKey = saveGeminiKey;
window.openCompilersModal = openCompilersModal;
window.closeCompilersModal = closeCompilersModal;
window.checkAllCompilers = checkAllCompilers;
window.openDiffModal = openDiffModal;
window.closeDiffModal = closeDiffModal;
window.applyDiffChanges = applyDiffChanges;
window.undoCodeChanges = undoCodeChanges;
window.fixAllSafeErrors = fixAllSafeErrors;
window.applyFullCorrectedCode = applyFullCorrectedCode;
window.copyCorrectedCode = copyCorrectedCode;
window.downloadPDF = downloadPDF;
window.clearEditor = clearEditor;
window.handleFileUpload = handleFileUpload;
window.onManualLanguageChange = onManualLanguageChange;
window.applyDetectedLanguage = applyDetectedLanguage;
window.dismissMismatchAlert = dismissMismatchAlert;
window.onCodeInput = onCodeInput;
window.startNewReview = startNewReview;
window.selectFeature = selectFeature;
window.quickSelectFeature = quickSelectFeature;
window.openToolsModal = openToolsModal;
window.closeToolsModal = closeToolsModal;
window.executeCurrentTool = executeCurrentTool;
window.applyToolsResultToEditor = applyToolsResultToEditor;
window.copyToolsResult = copyToolsResult;
window.openReportsModal = openReportsModal;
window.closeReportsModal = closeReportsModal;
window.openSettingsModal = openSettingsModal;
window.closeSettingsModal = closeSettingsModal;
window.saveUserSettings = saveUserSettings;
window.loadSession = loadSession;
window.deleteSession = deleteSession;
window.openSidebar = openSidebar;
window.closeSidebar = closeSidebar;
