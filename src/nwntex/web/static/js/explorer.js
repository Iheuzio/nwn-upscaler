const API_BASE = '/viewer/api';

let currentSource = null;
let currentPage = 1;
const PAGE_SIZE = 100;
let currentType = '';
let currentSearch = '';
let searchTimeout = null;

document.addEventListener('DOMContentLoaded', function() {
    loadSources();
    setupEventListeners();
});

function setupEventListeners() {
    document.getElementById('search-input').addEventListener('input', function() {
        clearTimeout(searchTimeout);
        searchTimeout = setTimeout(() => {
            currentSearch = this.value.trim();
            if (currentSource) {
                currentPage = 1;
                loadResources();
            }
        }, 300);
    });

    document.getElementById('search-btn').addEventListener('click', function() {
        currentSearch = document.getElementById('search-input').value.trim();
        if (currentSource) {
            currentPage = 1;
            loadResources();
        }
    });

    document.getElementById('type-filter').addEventListener('change', function() {
        currentType = this.value;
        if (currentSource) {
            currentPage = 1;
            loadResources();
        }
    });
}

async function loadSources() {
    try {
        const response = await fetch(`${API_BASE}/sources`, {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({index: 'build/index.json'})
        });
        const data = await response.json();
        renderSources(data.sources);
    } catch (err) {
        console.error('Failed to load sources:', err);
        document.getElementById('sources-container').innerHTML = '<div class="p-4 text-red-400">Failed to load sources</div>';
    }
}

function renderSources(sources) {
    const container = document.getElementById('sources-container');
    if (!sources || sources.length === 0) {
        container.innerHTML = '<div class="p-4 text-gray-500">No sources found</div>';
        return;
    }

    const html = sources.map(s => {
        const icon = getSourceIcon(s.kind);
        const typeCounts = Object.entries(s.types || {}).map(([t, c]) => `${c} ${t}`).join(', ');
        return `
            <div class="source-item border-b border-gray-700" data-source-id="${s.id}">
                <button class="w-full text-left p-3 hover:bg-gray-700 transition-colors" data-source="${s.id}">
                    <div class="flex items-center">
                        <span class="text-lg mr-2">${icon}</span>
                        <div class="flex-1 min-w-0">
                            <div class="font-medium text-gray-200 truncate">${escapeHtml(s.name)}</div>
                            <div class="text-xs text-gray-500">${s.count} resources</div>
                        </div>
                    </div>
                </button>
            </div>
        `;
    }).join('');

    container.innerHTML = html;

    container.querySelectorAll('[data-source]').forEach(btn => {
        btn.addEventListener('click', function() {
            const sourceId = this.dataset.source;
            selectSource(sourceId);
        });
    });
}

function getSourceIcon(kind) {
    const icons = {
        'key': '🔑',
        'bif': '📦',
        'erf': '📁',
        'hak': '🗂️',
        'override': '🔄',
        'loose': '📄'
    };
    return icons[kind] || '📦';
}

async function selectSource(sourceId) {
    currentSource = sourceId;
    currentPage = 1;
    currentSearch = '';
    document.getElementById('search-input').value = '';

    document.querySelectorAll('.source-item').forEach(el => {
        el.classList.remove('bg-gray-700');
    });
    document.querySelector(`[data-source-id="${sourceId}"]`).classList.add('bg-gray-700');

    await loadResources();
}

async function loadResources() {
    if (!currentSource) return;

    const container = document.getElementById('resources-container');
    container.innerHTML = '<div class="text-center py-8 text-gray-500">Loading...</div>';

    try {
        const params = new URLSearchParams({
            page: currentPage,
            page_size: PAGE_SIZE,
            type: currentType
        });
        const response = await fetch(`${API_BASE}/source/${currentSource}/browse?${params}`, {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({index: 'build/index.json'})
        });
        const data = await response.json();
        renderResources(data);
    } catch (err) {
        console.error('Failed to load resources:', err);
        container.innerHTML = '<div class="text-red-400">Failed to load resources</div>';
    }
}

function renderResources(data) {
    const container = document.getElementById('resources-container');
    const {resources, pagination} = data;

    if (!resources || resources.length === 0) {
        container.innerHTML = '<div class="text-center py-8 text-gray-500">No resources found</div>';
        return;
    }

    const html = resources.map(r => {
        const type = r.restype ? r.restype.toLowerCase() : 'unknown';
        const icon = getResourceIcon(type);
        const size = formatSize(r.size_bytes || 0);
        return `
            <div class="resource-item bg-gray-750 border border-gray-600 rounded p-2 mb-1 hover:bg-gray-700 cursor-pointer transition-colors" data-resref="${escapeHtml(r.resref)}" data-restype="${type}">
                <div class="flex items-center">
                    <span class="text-lg mr-2">${icon}</span>
                    <div class="flex-1 min-w-0">
                        <div class="font-medium text-gray-200 truncate">${escapeHtml(r.resref)}</div>
                        <div class="text-xs text-gray-500">${type.toUpperCase()} • ${size}</div>
                    </div>
                </div>
            </div>
        `;
    }).join('');

    container.innerHTML = html;

    container.querySelectorAll('.resource-item').forEach(el => {
        el.addEventListener('click', function() {
            const resref = this.dataset.resref;
            const restype = this.dataset.restype;
            loadPreview(resref, restype);
        });
    });
}

function getResourceIcon(type) {
    const icons = {
        'model': '📐',
        'texture': '🖼️',
        'audio': '🔊',
        'palette': '🎨',
        'tileset': '🧱',
        'script': '📜'
    };
    return icons[type] || '❓';
}

async function loadPreview(resref, restype) {
    const container = document.getElementById('preview-container');
    container.innerHTML = '<div class="text-center py-8 text-gray-500">Loading preview...</div>';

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
        renderPreview(data);
    } catch (err) {
        console.error('Failed to load preview:', err);
        container.innerHTML = '<div class="text-red-400">Failed to load preview</div>';
    }
}

function renderPreview(data) {
    const container = document.getElementById('preview-container');
    const restype = data.restype || '';

    if (restype === 'dds' || restype === 'tga') {
        renderImagePreview(container, data);
    } else if (restype === 'mdl' || restype === 'mdb' || restype === 'mdx') {
        renderMDLPreview(container, data);
    } else if (restype === 'wav' || restype === 'ogg' || restype === 'mp3') {
        renderAudioPreview(container, data);
    } else if (restype === 'plt' || restype === 'pls') {
        renderPLTPreview(container, data);
    } else {
        container.innerHTML = `<div class="text-center py-8 text-gray-500">No preview for type: ${restype.toUpperCase()}</div>`;
    }
}

function renderImagePreview(container, data) {
    const {resref, data: imgData} = data;
    if (imgData.error) {
        container.innerHTML = `<div class="text-red-400">${imgData.error}</div>`;
        return;
    }

    const ext = data.restype;
    const url = `${API_BASE}/image/${resref}.${ext}`;
    const size = `${imgData.width || 0} × ${imgData.height || 0}`;

    container.innerHTML = `
        <div class="space-y-3">
            <div class="text-sm text-gray-400">${size} • ${imgData.format || 'DDS'}</div>
            <div class="bg-gray-700 rounded overflow-hidden">
                <img src="${url}" class="w-full h-auto" style="max-height: 300px; object-fit: contain;" onerror="this.parentElement.innerHTML='<div class=\\'p-4 text-red-400\\'>Failed to load image</div>'">
            </div>
            <div class="text-xs text-gray-500">ResRef: ${escapeHtml(resref)}</div>
        </div>
    `;
}

function renderMDLPreview(container, data) {
    const {resref, data: mdlData} = data;
    if (mdlData.error) {
        container.innerHTML = `<div class="text-red-400">${mdlData.error}</div>`;
        return;
    }

    let html = `
        <div class="space-y-3">
            <div class="text-sm text-gray-400">Model: ${mdlData.reference_count || 0} texture reference(s)</div>
            <div id="model-container" class="bg-gray-700 rounded" style="height: 250px;"></div>
    `;

    if (mdlData.bitmaps && mdlData.bitmaps.length > 0) {
        html += `
            <table class="w-full text-xs">
                <tr class="border-b border-gray-600"><th class="text-left py-1 text-gray-400">Slot</th><th class="text-left py-1 text-gray-400">Texture</th></tr>
        `;
        mdlData.bitmaps.forEach(b => {
            html += `<tr><td class="py-1 text-gray-300">${escapeHtml(b.slot)}</td><td class="py-1 text-blue-400">${escapeHtml(b.resref)}.tga</td></tr>`;
        });
        html += '</table>';
    }

    html += `<div class="text-xs text-gray-500 mt-2">ResRef: ${escapeHtml(resref)}</div>`;
    html += '</div>';

    container.innerHTML = html;
    initThreeJS(container.querySelector('#model-container'), data);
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
    scene.background = new THREE.Color(0x374151);

    const camera = new THREE.PerspectiveCamera(75, container.clientWidth / container.clientHeight, 0.1, 1000);
    camera.position.z = 5;

    const renderer = new THREE.WebGLRenderer({antialias: true});
    renderer.setSize(container.clientWidth, container.clientHeight);
    container.appendChild(renderer.domElement);

    const controls = new THREE.OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;

    const ambientLight = new THREE.AmbientLight(0xffffff, 0.6);
    scene.add(ambientLight);
    const directionalLight = new THREE.DirectionalLight(0xffffff, 0.6);
    directionalLight.position.set(1, 1, 1);
    scene.add(directionalLight);

    const vertices = data.data.vertices || [];
    const faces = data.data.faces || [];
    
    let mesh;
    if (vertices.length > 0 && faces.length > 0) {
        const geometry = new THREE.BufferGeometry();
        const positionArray = new Float32Array(vertices.length * 3);
        for (let i = 0; i < vertices.length; i++) {
            positionArray[i * 3] = vertices[i][0];
            positionArray[i * 3 + 1] = vertices[i][1];
            positionArray[i * 3 + 2] = vertices[i][2];
        }
        
        const indexArray = new Uint32Array(faces.length * 3);
        for (let i = 0; i < faces.length; i++) {
            indexArray[i * 3] = faces[i][0];
            indexArray[i * 3 + 1] = faces[i][1];
            indexArray[i * 3 + 2] = faces[i][2];
        }
        
        geometry.setAttribute('position', new THREE.BufferAttribute(positionArray, 3));
        geometry.setIndex(new THREE.BufferAttribute(indexArray, 1));
        
        const uvs = data.data.uvs || [];
        if (uvs.length > 0) {
            const uvArray = new Float32Array(uvs.length * 2);
            for (let i = 0; i < uvs.length; i++) {
                uvArray[i * 2] = uvs[i][0];
                uvArray[i * 2 + 1] = uvs[i][1];
            }
            geometry.setAttribute('uv', new THREE.BufferAttribute(uvArray, 2));
        }
        
        geometry.computeVertexNormals();
        
        const center = new THREE.Vector3();
        geometry.computeBoundingBox();
        geometry.boundingBox.getCenter(center);
        geometry.translate(-center.x, -center.y, -center.z);
        
        const maxSize = Math.max(
            geometry.boundingBox.max.x - geometry.boundingBox.min.x,
            geometry.boundingBox.max.y - geometry.boundingBox.min.y,
            geometry.boundingBox.max.z - geometry.boundingBox.min.z
        );
        if (maxSize > 0) {
            const scale = 2 / maxSize;
            geometry.scale(scale, scale, scale);
        }
        
        camera.position.set(0, 0, 3);
        
        const material = new THREE.MeshStandardMaterial({color: 0x6366f1, side: THREE.DoubleSide});
        mesh = new THREE.Mesh(geometry, material);
        scene.add(mesh);
    } else {
        const geometry = new THREE.BoxGeometry(1, 1, 1);
        const material = new THREE.MeshStandardMaterial({color: 0x6366f1, wireframe: true});
        mesh = new THREE.Mesh(geometry, material);
        scene.add(mesh);
    }

    function animate() {
        requestAnimationFrame(animate);
        if (mesh) {
            mesh.rotation.x += 0.005;
            mesh.rotation.y += 0.005;
        }
        controls.update();
        renderer.render(scene, camera);
    }
    animate();
    
    window.addEventListener('resize', () => {
        if (container.clientWidth > 0 && container.clientHeight > 0) {
            camera.aspect = container.clientWidth / container.clientHeight;
            camera.updateProjectionMatrix();
            renderer.setSize(container.clientWidth, container.clientHeight);
        }
    });
}

function renderAudioPreview(container, data) {
    const {resref, data: audioData} = data;
    const url = audioData.url || '';
    const type = audioData.audio_type || 'wav';

    container.innerHTML = `
        <div class="space-y-3">
            <div class="text-sm text-gray-400">Audio: ${type.toUpperCase()}</div>
            <audio controls class="w-full" src="${url}">
                Your browser does not support the audio element.
            </audio>
            <div class="text-xs text-gray-500">ResRef: ${escapeHtml(resref)}</div>
        </div>
    `;
}

function renderPLTPreview(container, data) {
    const {resref, data: pltData} = data;
    if (pltData.error) {
        container.innerHTML = `<div class="text-red-400">${pltData.error}</div>`;
        return;
    }

    let html = `
        <div class="space-y-3">
            <div class="text-sm text-gray-400">${pltData.channel_count || 0} tint channel(s)</div>
    `;

    if (pltData.channels && pltData.channels.length > 0) {
        html += `
            <table class="w-full text-xs">
                <tr class="border-b border-gray-600"><th class="text-left py-1 text-gray-400">Channel</th><th class="text-left py-1 text-gray-400">Color</th><th class="text-left py-1 text-gray-400">Intensity</th></tr>
        `;
        pltData.channels.forEach(c => {
            html += `<tr><td class="py-1 text-gray-300">${escapeHtml(c.channel)}</td><td class="py-1"><span style="color:${c.color}">●</span> ${escapeHtml(c.color)}</td><td class="py-1 text-gray-300">${c.intensity}</td></tr>`;
        });
        html += '</table>';
    }

    html += `<div class="text-xs text-gray-500 mt-2">ResRef: ${escapeHtml(resref)}</div>`;
    html += '</div>';

    container.innerHTML = html;
}

function formatSize(bytes) {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i];
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}