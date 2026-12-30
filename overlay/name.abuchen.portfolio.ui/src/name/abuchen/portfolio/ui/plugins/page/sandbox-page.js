/*
 * The outer page around the frame of a plugin, see SandboxPage.java.
 *
 * It belongs to Portfolio Performance. The frame cannot reach it, and can only
 * send it messages: the name of a function of Portfolio Performance and texts
 * for it. Only the functions named by Portfolio Performance are called, and
 * only with as much text as one of them takes.
 */
window.ppSandbox = (function () {
    'use strict';

    /** more than any of the functions takes: it would only use up the memory of Portfolio Performance */
    const MOST_TEXTS = 3;
    const LONGEST_TEXT = 1024 * 1024;

    const frame = document.getElementById('pp-frame');
    let allowed = [];

    // calls that wait for their function: the browser adds it while the page is already running
    const waiting = [];

    function callAll() {
        while (waiting.length > 0) {
            const { call, texts } = waiting[0];
            if (typeof window[call] !== 'function') {
                window.setTimeout(callAll, 10);
                return;
            }
            waiting.shift();
            try {
                window[call](...texts);
            } catch (error) {
                console.error(error);
            }
        }
    }

    window.addEventListener('message', function (event) {
        // nobody else has a way to this page, and nothing else is taken for a call
        if (event.source !== frame.contentWindow || !event.data || !Array.isArray(event.data.texts))
            return;

        const { call, texts } = event.data;
        if (!allowed.includes(call) || texts.length > MOST_TEXTS
                || !texts.every((text) => typeof text === 'string' && text.length <= LONGEST_TEXT))
            return;

        if (waiting.push({ call: call, texts: texts }) === 1)
            callAll();
    });

    return {
        /** @param {string[]} names the functions the frame may have called */
        allow: function (names) {
            allowed = names;
        },
        /** Hands a message of Portfolio Performance to the frame. */
        tell: function (message) {
            frame.contentWindow.postMessage(message, '*');
        }
    };
})();
