/*
 * Starts Python in a worker and runs one script with it. Python is started before
 * there is a script, and loads the modules that most plugins use.
 *
 * What the script does can reach nothing but this worker: it has no page, and
 * the sandbox of the page that made it, see SandboxPage.java, forbids it the
 * network and the files of the computer. The files it sees are copies in the
 * memory of the worker.
 */

/** Pyodide asks for its files by address; it gets them from the memory instead. */
function serve(core) {
    self.fetch = async (address) => {
        const name = String(address).split('/').pop();
        if (name === 'python_stdlib.zip')
            return new Response(core.library);
        if (name === 'pyodide.asm.wasm')
            return new Response();
        throw new TypeError('A plugin has no access to the network: ' + address);
    };
    // already compiled, so the answer above is not needed
    WebAssembly.instantiateStreaming = async (response, imports) =>
        ({ module: core.python, instance: await WebAssembly.instantiate(core.python, imports) });
}

async function startPython(core, options) {
    serve(core);

    const { loadPyodide } = await import(core.loader);
    const { default: createPyodideModule } = await import(core.module);
    const nowhere = 'https://pyodide.invalid/';

    return loadPyodide(Object.assign({
        indexURL: nowhere,
        packageBaseUrl: nowhere,
        createPyodideModule: createPyodideModule,
        // the version of Python; its list of further packages is empty
        lockFileContents: core.lock
    }, options));
}

/** Python with the function "run_plugin", from a copy of the memory if there is one. */
async function pythonFor(core, memory) {
    if (memory) {
        try {
            return await startPython(core, { _loadSnapshot: memory });
        } catch (error) {
            // this browser cannot use the copy: start from the beginning
            console.warn(String(error));
        }
    }

    const python = await startPython(core, {});
    python.runPython(core.runPlugin);
    return python;
}

function write(python, files) {
    for (const [name, content] of Object.entries(files)) {
        python.FS.mkdirTree(name.slice(0, name.lastIndexOf('/')));
        python.FS.writeFile(name, content);
    }
}

/** A file of this many bytes is only named in the result. */
const LIBRARY = 100000;

/** Everything that does not depend on the script. */
async function prepare(core, memory, shared) {
    const python = await pythonFor(core, memory);

    // Nothing is ever put into this buffer, but Python now looks into it all the time and leaves its own
    // code for a moment. WebKit can end a worker only then; an endless loop would go on for ever.
    python.setInterruptBuffer(new Uint8Array(1));

    const libraries = [];
    if (shared) {
        write(python, shared.files);
        python.globals.get('prepare')(shared.modules);

        for (const [name, content] of Object.entries(shared.files)) {
            if (content.length >= LIBRARY)
                libraries.push({ name: name, text: new TextDecoder().decode(content) });
        }
    }
    return { python: python, shared: shared, libraries: libraries };
}

/**
 * A page contains the libraries it uses. The way out is slow for a long text, and Portfolio Performance has
 * these files: it gets their names and puts their text back, see ScriptRunner.java.
 */
function nameLibraries(text, libraries, id) {
    return libraries.reduce((page, library) =>
        page.replace(library.text, () => 'pp-file:' + id + ':' + library.name + ';'), text);
}

function run({ python, shared, libraries }, job) {
    // a plugin that does not say that it uses the shared files does not find them
    if (shared && !job.modules)
        Object.keys(shared.files).forEach((name) => python.FS.unlink(name));

    write(python, job.files);
    self.postMessage({ isStarting: true });

    const call = python.globals.get('run_plugin');
    const result = JSON.parse(call(job.script, job.input, job.modules || '', shared ? shared.modules : '',
        job.output, job.maxOutput));
    result.stdout = nameLibraries(result.stdout, libraries, job.id);
    return result;
}

/** what {@link prepare} returns */
let prepared = null;

self.onmessage = async (event) => {
    const { core, isFirst, memory, shared, job } = event.data;

    try {
        if (job) {
            self.postMessage(run(await prepared, job));
        } else if (isFirst) {
            const python = await startPython(core, { _makeSnapshot: true });
            python.runPython(core.runPlugin);
            self.postMessage({ memory: python.makeMemorySnapshot() });
        } else {
            prepared = prepare(core, memory, shared);
            // what went wrong is said to the script that waits for it
            prepared.catch(() => {});
        }
    } catch (error) {
        self.postMessage({ end: 'NOT_STARTED', message: String(error) });
    }
};
