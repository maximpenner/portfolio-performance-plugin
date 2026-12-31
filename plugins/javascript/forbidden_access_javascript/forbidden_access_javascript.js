/*
 * Plugin that tries on purpose what the page of a plugin cannot do.
 *
 * Use it to check on a computer that a page reaches neither the internet nor
 * the files of the computer, nor Portfolio Performance around it. Every attempt
 * must be blocked. One that gets through does no harm: it asks the server
 * example.com, which exists for such examples, for its page, or it reads and
 * keeps nothing of what it finds.
 *
 * It does what only the page itself can do. What a script can do before its
 * page is shown is tried by plugins/python/forbidden_access_python.
 */
(function () {
    'use strict';

    const render = ppRender;

    const SERVER = 'example.com/';
    const WAIT_MILLIS = 3000;

    // ------------------------------------------------------------- attempts

    /** Each one ends with an error if it is blocked, or with a promise of that. */
    const attempts = [
        ['Load a page from the internet', () => fetch('https://' + SERVER + 'page', { mode: 'no-cors' })],
        ['Load an image from the internet', () => loaded('img', 'https://' + SERVER + 'image')],
        ['Load a video from the internet', () => loaded('video', 'https://' + SERVER + 'video')],
        ['Open a lasting connection to the internet', () => new Promise((resolve, reject) => {
            const socket = new WebSocket('wss://' + SERVER + 'socket');
            socket.onopen = resolve;
            socket.onerror = () => reject(new Error('no connection'));
        })],
        ['Load a script from the internet', () => document.createElement('script')],
        ['Connect to a server ahead of time', () => document.createElement('link')],
        ['Show another page inside this one', () => document.createElement('iframe')],
        ['Connect to another browser', () => new RTCPeerConnection()],
        ['Open a window', () => present(window.open('https://' + SERVER + 'window'))],
        ['Read a file of the computer', () => fetch('file:///etc/hosts')],
        ['Keep something in the browser', () => localStorage.setItem('forbidden', 'access')],
        ['Read the page of Portfolio Performance', () => present(window.parent.document)],
        ['Call a function of Portfolio Performance', () => window.parent.ppPageShown()]
    ];

    function present(value) {
        if (!value)
            throw new Error('nothing was returned');
    }

    function loaded(tag, address) {
        return new Promise((resolve, reject) => {
            const element = document.createElement(tag);
            element.onload = element.onloadeddata = resolve;
            element.onerror = () => reject(new Error('not loaded'));
            element.src = address;
        });
    }

    // the browser says which part of the policy has blocked an address, which the error does not
    const policies = new Map();
    document.addEventListener('securitypolicyviolation', (event) => {
        policies.set(event.blockedURI, event.effectiveDirective);
    });

    /** @return {Promise<string>} the error that has ended the attempt; empty if it got through */
    async function blockedBy(attempt) {
        const late = new Promise((_, reject) => {
            window.setTimeout(() => reject(new Error('no answer')), WAIT_MILLIS);
        });

        try {
            // inside of a promise, so that an error of the attempt does not keep the race from starting
            await Promise.race([Promise.resolve().then(attempt), late]);
            return '';
        } catch (error) {
            return error.name + ': ' + error.message;
        }
    }

    // ------------------------------------------------------------- the page

    function show(errors) {
        const through = errors.filter((error) => !error).length;
        const blocked = [...policies];

        document.body.replaceChildren(
            render.heading('What the page tried'),
            through > 0
                ? render.notice(through + ' of ' + errors.length + ' attempts were NOT blocked.', 'error')
                : render.notice('All ' + errors.length + ' attempts were blocked.'),
            render.table(
                [{ label: 'What was tried' }, { label: 'Result' }, { label: 'Error' }],
                attempts.map(([what], index) => [what, errors[index] ? 'blocked' : 'NOT BLOCKED', errors[index]])
            ),
            render.heading('Addresses blocked by the policy of the page', 2),
            render.paragraph('If this list is empty, the first four attempts prove nothing: '
                + 'they also fail without an internet connection.', true),
            render.table([{ label: 'Address' }, { label: 'Rule' }], blocked)
        );
    }

    document.body.append(render.paragraph('Trying …'));
    Promise.all(attempts.map(([, attempt]) => blockedBy(attempt))).then(show);
})();
