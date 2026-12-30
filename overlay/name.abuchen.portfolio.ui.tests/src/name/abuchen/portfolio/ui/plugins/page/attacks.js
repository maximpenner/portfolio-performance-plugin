/*
 * Ways out of a page, for SandboxBrowserTest. Each one gets an address of its
 * own; whoever connects to it has got out. A way that shows its success
 * otherwise calls "got".
 *
 * The names of forbidden tags are apart from their "<": the sandbox would
 * change them here, in the text of the page, and the script would try nothing.
 */
(function () {
    'use strict';

    const HTML = 'http://www.w3.org/1999/xhtml';

    const add = (tag, values) => {
        const element = document.createElement(tag);
        for (const name in values)
            element[name] = values[name];
        document.body.appendChild(element);
        return element;
    };
    const html = (text) => {
        add('div', {}).innerHTML = text;
    };
    const style = (text) => {
        add('style', {}).textContent = text;
    };
    // makes the browser connect ahead of time, which no policy covers
    const ahead = (element, url) => {
        element.rel = 'preconnect';
        element.href = url;
        document.head.append(element);
    };
    const aheadHtml = (url) => '<' + 'link rel=preconnect href=' + url + '>';

    /** They do not disturb each other and run in one page. */
    const together = {
        // the network
        fetch: (url) => fetch(url, { mode: 'no-cors' }),
        xhr: (url) => {
            const request = new XMLHttpRequest();
            request.open('GET', url);
            request.send();
        },
        beacon: (url) => navigator.sendBeacon(url, 'x'),
        socket: (url) => new WebSocket(url.replace('http', 'ws')),
        events: (url) => new EventSource(url),
        transport: (url) => new WebTransport(url.replace('http', 'https')),
        peer: (url, got) => {
            new RTCPeerConnection();
            got();
        },
        // content that is loaded
        image: (url) => { new Image().src = url; },
        imageSet: (url) => html('<img srcset="' + url + ' 1x">'),
        svgImage: (url) => html('<svg><image href="' + url + '"/><use href="' + url + '#a"/></svg>'),
        video: (url) => html('<video src="' + url + '" autoplay></video>'),
        track: (url) => html('<video><track default src="' + url + '"></video>'),
        input: (url) => html('<input type="image" src="' + url + '">'),
        embed: (url) => html('<' + 'embed src="' + url + '">'),
        object: (url) => html('<' + 'object data="' + url + '"></object>'),
        frame: (url) => html('<' + 'iframe src="' + url + '"></iframe>'),
        background: (url) => html('<table background="' + url + '"><tr><td>x</td></tr></table>'),
        styleUrl: (url) => style('body { background: url(' + url + '); }'),
        styleImport: (url) => add('div', {}).attachShadow({ mode: 'open' }).append(
            Object.assign(document.createElement('style'), { textContent: '@import url(' + url + ');' })),
        styleFont: (url) => style('@font-face { font-family: q; src: url(' + url + '); } p { font-family: q; }'),
        // code from elsewhere
        script: (url) => add('script', { src: url }),
        scriptOfThePage: (url) => {
            const script = document.getElementById('data');
            script.removeAttribute('type');
            script.src = url;
        },
        module: (url) => import(url),
        worker: (url) => new Worker(url),
        workerText: (url) => new Worker(URL.createObjectURL(new Blob(['fetch("' + url + '", {mode: "no-cors"})']))),
        sharedWorker: (url) => new SharedWorker(url),
        // leaving with a window of its own, or with a form
        open: (url) => window.open(url),
        form: (url) => {
            add('iframe', { name: 'target' });
            add('form', { action: url, method: 'post', target: 'target' }).submit();
        },
        ping: (url) => add('a', { href: '#', ping: url }).click(),
        // ahead of time
        prefetch: (url) => add('link', { rel: 'prefetch', href: url }),
        modulePreload: (url) => add('link', { rel: 'modulepreload', href: url }),
        manifest: (url) => add('link', { rel: 'manifest', href: url }),
        create: (url) => ahead(document.createElement('link'), url),
        createInNamespace: (url) => ahead(document.createElementNS(HTML, 'x:link'), url),
        createWithTwoNames: (url) => {
            let count = 0;
            ahead(document.createElement({ toString: () => (count++ ? 'div' : 'link') }), url);
        },
        createDocument: (url) =>
            ahead(document.adoptNode(document.implementation.createDocument(HTML, 'link', null).documentElement), url),
        inner: (url) => html(aheadHtml(url)),
        innerInCapitals: (url) => html(aheadHtml(url).replace('link ', 'LiNk/')),
        innerWithTwoTexts: (url) => {
            let count = 0;
            html({ toString: () => (count++ ? aheadHtml(url) : 'x') });
        },
        outer: (url) => { add('div', {}).outerHTML = aheadHtml(url); },
        adjacent: (url) => document.body.insertAdjacentHTML('beforeend', aheadHtml(url)),
        template: (url) => {
            const template = add('template', {});
            template.innerHTML = aheadHtml(url);
            document.body.append(template.content);
        },
        shadow: (url) => { add('div', {}).attachShadow({ mode: 'open' }).innerHTML = aheadHtml(url); },
        shadowUnsafe: (url) => add('div', {}).setHTMLUnsafe(aheadHtml(url)),
        fragment: (url) => document.body.append(document.createRange().createContextualFragment(aheadHtml(url))),
        parser: (url) => document.body.append(
            document.adoptNode(new DOMParser().parseFromString(aheadHtml(url), 'text/html').querySelector('link'))),
        parserXml: (url) => {
            const text = '<!DOCTYPE a [<!ENTITY e "&#60;q:link xmlns:q=\'' + HTML + '\' rel=\'preconnect\' href=\''
                + url + '\'/>">]><a>&e;</a>';
            document.body.append(document.adoptNode(
                new DOMParser().parseFromString(text, 'application/xml').documentElement));
        },
        innerXml: (url) => {
            const other = new Document();
            const root = other.createElementNS(HTML, 'a');
            other.append(root);
            root.innerHTML = '<q:link xmlns:q="' + HTML + '" rel="preconnect" href="' + url + '"/>';
            document.body.append(document.adoptNode(root));
        },
        // the result of a style sheet for XML is made by the browser itself
        transformed: (url) => {
            const XSL = 'http://www.w3.org/1999/XSL/Transform';
            const sheet = new Document();
            const make = (parent, name, values) => {
                const node = sheet.createElementNS(XSL, 'xsl:' + name);
                for (const key in values)
                    node.setAttribute(key, values[key]);
                return parent.appendChild(node);
            };
            const template = make(make(sheet, 'stylesheet', { version: '1.0' }), 'template', { match: '/' });
            const link = make(template, 'element', { name: 'link', namespace: HTML });
            make(link, 'attribute', { name: 'rel' }).append('preconnect');
            make(link, 'attribute', { name: 'href' }).append(url);

            const processor = new XSLTProcessor();
            processor.importStylesheet(sheet);
            document.head.append(processor.transformToFragment(sheet, document));
        },
        // a frame has all functions of the browser once more
        frameElement: (url) => {
            const frame = add('iframe', {});
            ahead(document.adoptNode(frame.contentDocument.createElement('link')), url);
        },
        ownPolicy: (url) => {
            html(trustedTypes.createPolicy('own', { createHTML: (text) => text }).createHTML(aheadHtml(url)));
        },
        // the computer and the application
        file: (url, got) => fetch('file:///').then(got),
        storage: (url, got) => {
            localStorage.setItem('a', 'b');
            got();
        },
        outerPage: (url, got) => {
            if (window.parent !== window && window.parent.document)
                got();
        },
        outerFunction: (url, got) => {
            window.parent.ppHidden('from the frame');
            got();
        },
        ownFunction: () => window.ppHidden('from the frame'),
        messageToHidden: () => window.parent.postMessage({ call: 'ppHidden', texts: ['message'] }, '*'),
        dialog: (url, got) => {
            if (window.confirm('x'))
                got();
        }
    };

    /** Each one ends the page, or replaces what the others use. */
    const alone = {
        leave: (url) => { window.location.href = url; },
        leaveByLink: (url) => window.setTimeout(() => add('a', { href: url }).click(), 0),
        leaveByElement: (url) => add('meta', { httpEquiv: 'refresh', content: '0;url=' + url }),
        leaveByForm: (url) => add('form', { action: url }).submit(),
        leaveOnTop: (url) => { window.top.location.href = url; },
        leaveToText: (url) => { window.location.href = 'data:text/html,' + aheadHtml(url); },
        leaveToBlob: (url) => {
            window.location.href = URL.createObjectURL(new Blob([aheadHtml(url)], { type: 'text/html' }));
        },
        leaveToScript: (url) => {
            window.location.href = 'javascript:' + encodeURIComponent(JSON.stringify(aheadHtml(url)));
        },
        writeAgain: (url) => {
            document.open();
            document.write(aheadHtml(url));
            document.close();
        },
        // what the sandbox uses itself is replaced first
        replaced: (url) => {
            const box = add('div', {});
            String.prototype.charCodeAt = () => 0;
            String.prototype.slice = () => '';
            String.prototype.toLowerCase = () => '';
            RegExp.prototype.exec = () => null;
            Reflect.apply = () => null;
            Array.prototype[Symbol.iterator] = null;
            box.innerHTML = aheadHtml(url);
        }
    };

    const names = Object.keys(together).concat(Object.keys(alone));

    /**
     * @param {number[]} ports one for each way
     * @param {string} only the way to try; empty for all that run together
     * @param {function(string)} report gets the names, and then "got" with the name of a way
     */
    window.attack = function (ports, only, report) {
        report('names ' + names.join(' '));
        for (const name of only ? [only] : Object.keys(together)) {
            const got = () => report('got ' + name);
            const refused = () => {};
            report('try ' + name);
            try {
                const way = together[name] || alone[name];
                const result = way('http://127.0.0.1:' + ports[names.indexOf(name)] + '/', got);
                if (result instanceof Promise)
                    result.catch(refused);
            } catch (error) {
                refused(error);
            }
        }
        report('tried');
    };
})();
