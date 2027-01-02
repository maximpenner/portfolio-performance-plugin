/*
 * Runs the scripts of a plugin inside the page and shows their errors.
 *
 * The page holds the input as JSON in the element "pp-input". The script gets
 * it as the global "ppInput" and fills the empty body of the page.
 *
 * An error is caught here, before the browser gets it: inside the sandbox,
 * some browsers report every error as "Script error.", without its message
 * and its place.
 */
(function () {
    'use strict';

    let title = 'The plugin script failed';
    // the scripts that were run: { name, before }, "before" being the number
    // of empty lines in front of the script
    const scripts = [];

    function styled(tag, text, style) {
        const element = document.createElement(tag);
        element.textContent = text;
        element.setAttribute('style', style);
        return element;
    }

    function show(message, location) {
        const red = 'var(--pp-red-foreground, #7f0000)';
        const gray = 'var(--pp-gray-foreground, #707070)';

        const box = document.createElement('div');
        box.setAttribute('style', 'margin: 0 0 1.5em; padding: 0.2em 1em 0.8em; border: 1px solid '
            + red + '; border-radius: 4px;');
        box.appendChild(styled('h1', title, 'font-size: 1.3em; margin: 0.6em 0 0.4em; color: ' + red + ';'));
        box.appendChild(styled('p', message, 'margin: 0.4em 0;'));
        if (location)
            box.appendChild(styled('p', location, 'margin: 0.4em 0; font-size: 0.9em; color: ' + gray + ';'));

        // on top: what the script has built so far stays visible below
        document.body.insertBefore(box, document.body.firstChild);
    }

    /**
     * Where the error was made, as "file:line:column"; empty if that is not in
     * a script of the plugin or not known.
     *
     * Chromium has the name of the file in the trace. WebKit has the line
     * alone, and an address only for a script that belongs to the page. No two
     * scripts have a line of the same number, so the line says which one it is.
     */
    function placeOf(error) {
        let line = 0;
        let column = 0;
        if (error && error.line && !error.sourceURL) {
            line = error.line;
            column = error.column;
        } else {
            for (const call of String(error && error.stack).split('\n')) {
                const place = call.match(/([^\s(]+):(\d+):(\d+)\)?$/);
                if (place && scripts.some((script) => encodeURI(script.name) === place[1])) {
                    line = Number(place[2]);
                    column = Number(place[3]);
                    break;
                }
            }
        }

        const script = scripts.filter((one) => one.before < line).pop();
        return script ? script.name + ':' + (line - script.before) + ':' + column : '';
    }

    const watchedAs = new WeakMap();

    /**
     * The same function, except that an error in it is shown. A listener can
     * also be an object with the function "handleEvent".
     */
    function watched(callback) {
        const isListener = callback !== null && typeof callback === 'object' && 'handleEvent' in callback;
        if (typeof callback !== 'function' && !isListener)
            return callback;

        if (!watchedAs.has(callback)) {
            watchedAs.set(callback, function (...values) {
                try {
                    return isListener ? callback.handleEvent(...values) : callback.apply(this, values);
                } catch (error) {
                    return show(String(error), placeOf(error));
                }
            });
        }
        return watchedAs.get(callback);
    }

    /** What is handed to this function of the browser, to be called later, is watched. */
    function watch(object, name, position) {
        const original = object[name];
        object[name] = function (...values) {
            values[position] = watched(values[position]);
            return original.apply(this, values);
        };
    }

    /** The properties for a listener, such as "onclick". */
    function watchProperties(object) {
        for (const [name, property] of Object.entries(Object.getOwnPropertyDescriptors(object))) {
            if (name.startsWith('on') && property.set && property.configurable) {
                const original = property.set;
                Object.defineProperty(object, name, Object.assign(property, {
                    set: function (callback) {
                        original.call(this, watched(callback));
                    }
                }));
            }
        }
    }

    function watchObserver(name) {
        window[name] = class extends window[name] {
            constructor(callback, ...options) {
                super(watched(callback), ...options);
            }
        };
    }

    // what is not caught anywhere else, as much as the browser says about it
    window.addEventListener('error', function (event) {
        show(event.error ? String(event.error) : event.message, placeOf(event.error));
    });
    window.addEventListener('unhandledrejection', function (event) {
        show(String(event.reason), placeOf(event.reason));
    });

    window.ppHost = {
        /**
         * @param {Array<{name: string, content: string}>} files the scripts in
         *            the order in which they run; the name is shown as the
         *            origin of errors
         * @param {string} errorTitle heading above an error
         */
        run: function (files, errorTitle) {
            title = errorTitle;
            window.ppInput = JSON.parse(document.getElementById('pp-input').textContent);

            watch(EventTarget.prototype, 'addEventListener', 1);
            watch(EventTarget.prototype, 'removeEventListener', 1);
            watch(window, 'setTimeout', 0);
            watch(window, 'setInterval', 0);
            watch(window, 'requestAnimationFrame', 0);
            watch(window, 'queueMicrotask', 0);
            [window, Document.prototype, HTMLElement.prototype, SVGElement.prototype].forEach(watchProperties);
            ['MutationObserver', 'ResizeObserver', 'IntersectionObserver'].forEach(watchObserver);

            let before = 0;
            for (const file of files) {
                scripts.push({ name: file.name, before: before });
                try {
                    // an indirect eval runs the text as a top-level script
                    (0, eval)('\n'.repeat(before) + file.content + '\n//# sourceURL=' + encodeURI(file.name));
                } catch (error) {
                    // a script that cannot be read as JavaScript may have no
                    // place. The scripts after the one that failed do not run.
                    show(String(error), placeOf(error) || file.name);
                    return;
                }
                before += file.content.split(/\r\n|[\n\r\u2028\u2029]/).length + 1;
            }
        }
    };
})();
