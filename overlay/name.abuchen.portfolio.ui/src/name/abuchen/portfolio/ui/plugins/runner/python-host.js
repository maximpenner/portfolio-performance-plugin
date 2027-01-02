/*
 * Keeps Python ready and runs the scripts of the plugins with it.
 *
 * This is the page in the sandbox of a browser nobody sees, see
 * PythonHost.java. Every script gets a worker of its own with a Python of its
 * own, which is thrown away after the run: a plugin finds nothing of another
 * plugin and leaves nothing behind, and a script that never ends is stopped
 * together with its worker.
 *
 * To start Python takes a while. The first worker therefore only starts it
 * and hands over its memory; the others begin with a copy of that memory. One
 * of them is always started ahead, loads the modules that most plugins use,
 * and waits for the next script.
 */
(function () {
    'use strict';

    /** a longer text is handed over in parts; the way out is an address in some browsers */
    const PART = 400000;

    /** Milliseconds from the end of a run to the start of the next worker: the page of the plugin is drawn first. */
    const PAUSE = 800;

    const running = new Map();

    /** @param {string} base64 */
    function decode(base64) {
        const text = atob(base64);
        const bytes = new Uint8Array(text.length);
        for (let index = 0; index < text.length; index++)
            bytes[index] = text.charCodeAt(index);
        return bytes;
    }

    /** @param {object} files base64 by the path of the file */
    function decodeAll(files) {
        return Object.fromEntries(Object.entries(files).map(([name, content]) => [name, decode(content)]));
    }

    /** The content of an element that holds base64, which is then removed. */
    function bytesOf(id) {
        const element = document.getElementById(id);
        const bytes = decode(element.textContent);
        element.remove();
        return bytes;
    }

    function textOf(id) {
        return new TextDecoder().decode(bytesOf(id));
    }

    function scriptOf(id) {
        return new Blob([bytesOf(id)], { type: 'text/javascript' });
    }

    /** what a worker loads from an address */
    const scripts = {
        worker: scriptOf('pp-worker'),
        loader: scriptOf('pp-pyodide'),
        module: scriptOf('pp-pyodide-module')
    };

    const core = {
        library: bytesOf('pp-python-library'),
        lock: textOf('pp-pyodide-lock'),
        // what runs a script inside of Python
        runPlugin: textOf('pp-run-plugin')
    };

    /**
     * Starts a worker. Its scripts have addresses that are made for it alone:
     * a plugin can withdraw every address it finds in its worker, and the
     * worker of the next plugin would not get its scripts any more.
     *
     * @param {object} message handed to the worker, together with the core
     * @returns {{worker: Worker, end: function()}}
     */
    function startWorker(message) {
        const addresses = {};
        for (const name of Object.keys(scripts))
            addresses[name] = URL.createObjectURL(scripts[name]);

        const worker = new Worker(addresses.worker, { type: 'module' });
        worker.postMessage(Object.assign({ core: Object.assign({}, core, addresses) }, message));

        return {
            worker: worker,
            end: () => {
                worker.terminate();
                for (const address of Object.values(addresses))
                    URL.revokeObjectURL(address);
            }
        };
    }

    // compiled once and shared by all workers, together with what the browser does to make it faster
    const compiled = WebAssembly.compile(bytesOf('pp-python')).then((python) => {
        core.python = python;
    });

    /** the memory of a Python that has just been started; null if it cannot be had */
    const memory = compiled.then(() => new Promise((resolve) => {
        const { worker, end } = startWorker({ isFirst: true });
        const done = (value) => {
            end();
            resolve(value);
        };
        worker.onmessage = (event) => done(event.data.memory || null);
        // without it every run starts Python anew, which works as well; if it does not, the run says why
        worker.onerror = () => done(null);
    }));

    /** the shared files, and the folder of the modules among them; null as long as no plugin needs them */
    let shared = null;

    /** the worker that waits for the next script; null if there is none */
    let waiting = null;

    async function prepare() {
        const copy = await memory;
        if (waiting)
            return;

        const next = startWorker({ memory: copy, shared: shared });
        // the next script starts another one, which says what is wrong
        next.worker.onerror = () => {
            next.end();
            waiting = null;
        };
        waiting = next;
    }

    function share(files, modules) {
        shared = { files: decodeAll(files), modules: modules };
        // it has loaded the files as they were before
        if (waiting)
            waiting.end();
        waiting = null;
        prepare();
    }

    function answer(id, result) {
        const text = JSON.stringify(result);
        const parts = Math.max(1, Math.ceil(text.length / PART));
        for (let index = 0; index < parts; index++)
            ppFrame.call('ppPythonAnswer', id, String(index === parts - 1),
                text.slice(index * PART, (index + 1) * PART));
    }

    function finish(id, result) {
        const run = running.get(id);
        if (!run)
            return;

        running.delete(id);
        clearTimeout(run.timer);
        if (run.end) {
            run.end();
            setTimeout(prepare, PAUSE);
        }
        if (result)
            answer(id, result);
    }

    async function start(job) {
        const run = {};
        running.set(job.id, run);

        const copy = await memory;
        // stopped while Python was being started
        if (!running.has(job.id))
            return;

        const { worker, end } = waiting || startWorker({ memory: copy, shared: shared });
        waiting = null;
        run.end = end;
        worker.onerror = (event) =>
            finish(job.id, { end: 'NOT_STARTED', message: event.message || 'The worker cannot be started.' });
        worker.onmessage = (event) => {
            // the time of the script counts, not the time Python needs
            if (event.data.isStarting) {
                run.started = performance.now();
                run.timer = setTimeout(() => finish(job.id, { end: 'TIMED_OUT', millis: job.timeoutMillis }),
                    job.timeoutMillis);
            } else {
                finish(job.id, Object.assign({ millis: performance.now() - (run.started || performance.now()) },
                    event.data));
            }
        };
        worker.postMessage({ job: Object.assign(job, { files: decodeAll(job.files) }) });
    }

    /** the parts of the messages that are still arriving, by id */
    const arriving = new Map();

    ppFrame.listen((message) => {
        if (message.stop !== undefined) {
            arriving.delete(message.stop);
            finish(message.stop, null);
            return;
        }

        const text = (arriving.get(message.id) || '') + message.part;
        if (message.isLast) {
            arriving.delete(message.id);
            const { job, files, modules } = JSON.parse(text);
            if (job)
                start(job);
            else
                share(files, modules);
        } else {
            arriving.set(message.id, text);
        }
    });

    prepare();
    ppFrame.call('ppPythonReady');
})();
