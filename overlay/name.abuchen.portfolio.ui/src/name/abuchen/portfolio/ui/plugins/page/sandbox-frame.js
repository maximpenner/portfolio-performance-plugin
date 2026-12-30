/*
 * The first scripts inside the frame of a plugin, see SandboxPage.java.
 *
 * What a plugin cannot do is forbidden by the frame and its policy. One thing
 * they do not cover: a <link> can make the browser look up a server ahead of
 * time ("preconnect"), and the name of the server can carry data. The first
 * part therefore takes away every way to make such an element, or a frame in
 * which all of this would be there again. It runs before any code of a plugin
 * and uses only what it has put aside itself, so that nothing a plugin
 * replaces later is ever called here.
 */
(function () {
    'use strict';

    const { apply, defineProperty, getOwnPropertyDescriptor } = Reflect;
    const { charCodeAt, slice, toLowerCase } = String.prototype;
    const localName = getOwnPropertyDescriptor(Element.prototype, 'localName').get;

    const FORBIDDEN = {
        __proto__: null,
        link: true, script: true, iframe: true, frame: true, frameset: true, fencedframe: true, portal: true,
        object: true, embed: true
    };

    function replace(object, name, value) {
        defineProperty(object, name, { value: value, enumerable: true, writable: false, configurable: false });
    }

    function remove(object, name) {
        if (object && name in object)
            replace(object, name, undefined);
    }

    function refuse(what) {
        throw new TypeError('The page of a plugin cannot use ' + what + '.');
    }

    /** The same HTML, with the start of every forbidden tag turned into text. */
    function harmless(html) {
        const text = '' + html;
        const length = text.length;
        let result = '';
        let done = 0;

        for (let start = 0; start < length; start++) {
            if (apply(charCodeAt, text, [start]) !== 60)
                continue;

            // the name ends at a space, "/" or ">"; XML has a prefix before it
            let name = start + 1;
            let end = name;
            for (; end < length; end++) {
                const sign = apply(charCodeAt, text, [end]);
                if (sign <= 32 || sign === 47 || sign === 60 || sign === 62)
                    break;
                if (sign === 58)
                    name = end + 1;
            }

            if (FORBIDDEN[apply(toLowerCase, apply(slice, text, [name, end]), [])]) {
                result += apply(slice, text, [done, start]) + '&lt;';
                done = start + 1;
            }
            start = end - 1;
        }

        return result + apply(slice, text, [done]);
    }

    /** Lets a method of the browser return an element only if it is not forbidden. */
    function guard(object, name, count) {
        const original = object[name];
        replace(object, name, function (first, second) {
            const element = apply(original, this, count === 1 ? [first] : [first, second]);
            const tag = apply(localName, element, []);
            return FORBIDDEN[tag] ? refuse('<' + tag + '>') : element;
        });
    }

    /** Lets a method of the browser have its HTML only without forbidden tags. */
    function clean(object, name, position) {
        const original = object[name];
        replace(object, name, function (first, second) {
            return apply(original, this, position === 0 ? [harmless(first), second] : [first, harmless(second)]);
        });
    }

    function cleanProperty(object, name) {
        const { get, set } = getOwnPropertyDescriptor(object, name);
        defineProperty(object, name, {
            get: get,
            set: function (html) {
                apply(set, this, [html === null ? '' : harmless(html)]);
            },
            enumerable: true,
            configurable: false
        });
    }

    guard(Document.prototype, 'createElement', 1);
    guard(Document.prototype, 'createElementNS', 2);

    if (window.trustedTypes) {
        // the browser itself sends every HTML through this, see the policy of the frame
        window.trustedTypes.createPolicy('default', {
            createHTML: harmless,
            createScript: (code) => code
        });
    } else {
        cleanProperty(Element.prototype, 'innerHTML');
        cleanProperty(Element.prototype, 'outerHTML');
        cleanProperty(ShadowRoot.prototype, 'innerHTML');
        clean(Element.prototype, 'insertAdjacentHTML', 1);
        clean(Range.prototype, 'createContextualFragment', 0);
        remove(Document.prototype, 'write');
        remove(Document.prototype, 'writeln');
    }

    // XML has more ways to write a tag than the function above knows
    const parse = DOMParser.prototype.parseFromString;
    replace(DOMParser.prototype, 'parseFromString', function (html, type) {
        const kind = '' + type;
        return kind === 'text/html' ? apply(parse, this, [harmless(html), kind]) : refuse('DOMParser for ' + kind);
    });
    remove(DOMImplementation.prototype, 'createDocument');
    remove(window, 'XSLTProcessor');

    // further ways to hand over HTML, and an element that is a <link> under another name
    remove(Element.prototype, 'setHTML');
    remove(Element.prototype, 'setHTMLUnsafe');
    remove(ShadowRoot.prototype, 'setHTML');
    remove(ShadowRoot.prototype, 'setHTMLUnsafe');
    remove(Document, 'parseHTML');
    remove(Document, 'parseHTMLUnsafe');
    const define = CustomElementRegistry.prototype.define;
    replace(CustomElementRegistry.prototype, 'define', function (name, element) {
        apply(define, this, [name, element]);
    });
    const execute = Document.prototype.execCommand;
    replace(Document.prototype, 'execCommand', function (command) {
        return command === 'copy' && apply(execute, this, ['copy']);
    });

    // Portfolio Performance has the key for "select all" and tells the page, see SandboxBrowser.java
    window.addEventListener('message', function (event) {
        if (event.source === window.parent && event.data && event.data.selectAll === true)
            apply(execute, document, ['selectAll']);
    });

    // connections between browsers, which no policy covers everywhere
    for (const name of Object.getOwnPropertyNames(window)) {
        if (/^(webkit|moz)?RTC/.test(name))
            remove(window, name);
    }
})();

/** The way from the frame to Portfolio Performance, which checks every call. */
window.ppFrame = {
    /** Asks the outer page to call a function of Portfolio Performance; there is no answer. */
    call: function (name, ...texts) {
        window.parent.postMessage({ call: name, texts: texts.map(String) }, '*');
    },
    /** @param {function(object)} listener gets every message of Portfolio Performance */
    listen: function (listener) {
        window.addEventListener('message', function (event) {
            if (event.source === window.parent)
                listener(event.data);
        });
    },
    /**
     * Gives the page a function that hands over a JSON text.
     *
     * The function returns whether the text can be kept: false if it is
     * longer than maxLength or no JSON.
     */
    offer: function (name, maxLength) {
        // the browser may add a function of this name itself, which does not work in the frame
        Object.defineProperty(window, name, {
            value: function (json) {
                const text = String(json);
                try {
                    JSON.parse(text);
                } catch (error) {
                    return false;
                }
                if (text.length > maxLength)
                    return false;

                window.ppFrame.call(name, text);
                return true;
            }
        });
    }
};

// a link to the internet would replace the page of the plugin: Portfolio Performance opens it, if the user agrees
window.addEventListener('click', function (event) {
    const link = event.target instanceof Element && event.target.closest('a[href]');
    if (link && !event.defaultPrevented && /^(https?|mailto):/i.test(link.href)) {
        event.preventDefault();
        window.ppFrame.call('ppOpenLink', link.href);
    }
});
