const API_BASE = '/viewer/api';

async function loadResource(resref) {
    try {
        const response = await fetch(`${API_BASE}/resource/${resref}`, {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({
                index: 'build/index.json',
                source_root: 'work/source',
                processed_root: 'work/processed'
            })
        });
        const data = await response.json();
        if (data.error) {
            document.getElementById('preview-content').innerHTML = `<div class="text-red-400">${data.error}</div>`;
            return;
        }
        renderPreview(data);
        document.getElementById('info-content').textContent = JSON.stringify(data, null, 2);
        renderReferences(data);
    } catch (err) {
        console.error(err);
        document.getElementById('preview-content').innerHTML = '<div class="text-red-400">Error loading resource</div>';
    }
}

function renderPreview(data) {
    const container = document.getElementById('preview-content');
    const restype = data.restype;

    if (restype === 'dds' || restype === 'tga') {
        renderImagePreview(data, container);
    } else if (restype === 'mdl' || restype === 'mdb' || restype === 'mdx') {
        renderMDLPreview(data, container);
    } else if (restype === 'wav' || restype === 'ogg' || restype === 'mp3') {
        renderAudioPreview(data, container);
    } else if (restype === 'plt' || restype === 'pls') {
        renderPLTPreview(data, container);
    } else {
        container.innerHTML = `<div class="text-gray-500">No preview available for type: ${restype.toUpperCase()}</div>`;
    }
}

function renderImagePreview(data, container) {
    const {resref, data: imgData} = data;
    if (imgData.error) {
        container.innerHTML = `<div class="text-red-400">${imgData.error}</div>`;
        return;
    }

    const url = `${API_BASE}/image/${resref}.${imgData.format ? 'dds' : 'tga'}`;
    const size = `${imgData.width || 0} × ${imgData.height || 0}`;

    container.innerHTML = `
        <div class="p-4 w-full">
            <div class="text-sm text-gray-400 mb-2">${size} • ${data.restype.toUpperCase()}</div>
            <img src="${url}" class="max-w-full max-h-[400px] object-contain" onerror="this.parentElement.innerHTML='<div class=\\'p-4 text-red-400\\'>Failed to load image</div>'">
        </div>
    `;
}

function renderMDLPreview(data, container) {
    const {resref, data: mdlData} = data;
    if (mdlData.error) {
        container.innerHTML = `<div class="text-red-400">${mdlData.error}</div>`;
        return;
    }

    container.innerHTML = `
        <div class="p-4 w-full">
            <div class="text-sm text-gray-400 mb-2">Model: ${mdlData.reference_count || 0} texture reference(s)</div>
            <div id="model-viewer" class="w-full h-[300px] bg-gray-900 rounded"></div>
        </div>
    `;

    initThreeJS(container.querySelector('#model-viewer'), data);
}

function initThreeJS(container, data) {
    if (!window.THREE) {
        const script = document.createElement('script');
        script.src = 'https://cdn.jsdelivr.net/npm/three@0.155.0/build/three.min.js';
        script.onload = () => {
            const script2 = document.createElement('script');
            script2.src = 'https://cdn.jsdelivr.net/npm/three@0.155.0/examples/js/controls/OrbitControls.js';
            script2.onload = () => createModelViewer(container, data);
            document.head.appendChild(script2);
        };
        document.head.appendChild(script);
    } else {
        createModelViewer(container, data);
    }
}

function createModelViewer(container, data) {
    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x111827);

    const camera = new THREE.PerspectiveCamera(75, container.clientWidth / container.clientHeight, 0.1, 1000);
    camera.position.z = 5;

    const renderer = new THREE.WebGLRenderer({antialias: true});
    renderer.setSize(container.clientWidth, container.clientHeight);
    container.appendChild(renderer.domElement);

    const controls = new THREE.OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;

    const ambientLight = new THREE.AmbientLight(0xffffff, 0.7);
    scene.add(ambientLight);
    const directionalLight = new THREE.DirectionalLight(0xffffff, 0.5);
    directionalLight.position.set(1, 1, 1);
    scene.add(directionalLight);

    const geometry = new THREE.BoxGeometry(1, 1, 1);
    const material = new THREE.MeshStandardMaterial({color: 0x6366f1, wireframe: true});
    const cube = new THREE.Mesh(geometry, material);
    scene.add(cube);

    function animate() {
        requestAnimationFrame(animate);
        cube.rotation.x += 0.01;
        cube.rotation.y += 0.01;
        controls.update();
        renderer.render(scene, camera);
    }
    animate();
}

function renderAudioPreview(data, container) {
    const {resref, data: audioData} = data;
    const url = audioData.url || '';
    const type = audioData.audio_type || 'wav';

    container.innerHTML = `
        <div class="p-4 w-full">
            <div class="text-sm text-gray-400 mb-2">Audio: ${type.toUpperCase()}</div>
            <audio controls class="w-full" src="${url}">
                Your browser does not support the audio element.
            </audio>
        </div>
    `;
}

function renderPLTPreview(data, container) {
    const {resref, data: pltData} = data;
    if (pltData.error) {
        container.innerHTML = `<div class="text-red-400">${pltData.error}</div>`;
        return;
    }

    let html = `
        <div class="p-4 w-full">
            <div class="text-sm text-gray-400 mb-2">${pltData.channel_count || 0} tint channel(s)</div>
    `;

    if (pltData.channels && pltData.channels.length > 0) {
        html += `
            <table class="w-full text-xs">
                <tr class="border-b border-gray-600"><th class="text-left py-1 text-gray-400">Channel</th><th class="text-left py-1 text-gray-400">Color</th><th class="text-left py-1 text-gray-400">Intensity</th></tr>
        `;
        pltData.channels.forEach(c => {
            html += `<tr><td class="py-1 text-gray-300">${c.channel}</td><td class="py-1"><span style="color:${c.color}">●</span> ${c.color}</td><td class="py-1 text-gray-300">${c.intensity}</td></tr>`;
        });
        html += '</table>';
    }

    html += '</div>';

    container.innerHTML = html;
}

function renderReferences(data) {
    const container = document.getElementById('references-content');
    if (!data.references || data.references.length === 0) {
        container.innerHTML = '<div class="text-gray-500">No references found</div>';
        return;
    }

    let html = '<table class="w-full text-sm"><tr><th class="text-left border-b border-gray-600 pb-1 text-gray-400">Type</th><th class="text-left border-b border-gray-600 pb-1 text-gray-400">Reference</th></tr>';
    data.references.forEach(r => {
        html += `<tr><td class="py-1 text-gray-300">${r.restype || 'unknown'}</td><td class="py-1 text-gray-300">${r.resref || r}</td></tr>`;
    });
    html += '</table>';

    container.innerHTML = html;
}