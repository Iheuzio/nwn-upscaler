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
            document.getElementById('viewer-container').classList.add('hidden');
            document.getElementById('not-found').classList.remove('hidden');
            return;
        }
        document.getElementById('viewer-container').classList.remove('hidden');
        document.getElementById('not-found').classList.add('hidden');
        renderPreview(data);
        document.getElementById('info-content').textContent = JSON.stringify(data, null, 2);
        renderReferences(data);
    } catch (err) {
        console.error(err);
        document.getElementById('not-found').classList.remove('hidden');
    }
}

function showTab(tab) {
    document.querySelectorAll('.tab-content').forEach(el => el.classList.add('hidden'));
    document.querySelectorAll('[id^="tab-"]').forEach(el => {
        el.classList.remove('bg-blue-500', 'text-white');
        el.classList.add('bg-gray-700');
    });
    document.getElementById(`tab-${tab}`).classList.remove('hidden');
    document.getElementById(`tab-${tab}`).classList.remove('bg-gray-700');
    document.getElementById(`tab-${tab}`).classList.add('bg-blue-500', 'text-white');
}

function renderPreview(data) {
    const container = document.getElementById('preview-content');
    const restype = data.restype;
    if (restype === 'dds' || restype === 'tga') {
        container.innerHTML = renderImagePreview(data);
    } else if (restype === 'mdl') {
        container.innerHTML = renderMDLPreview(data);
    } else if (restype === 'plt') {
        container.innerHTML = renderPLTPreview(data);
    } else if (restype === 'wav' || restype === 'ogg') {
        container.innerHTML = renderAudioPreview(data);
    } else {
        container.innerHTML = `<p class="text-gray-400">No preview available for type: ${restype}</p>`;
    }
}

function renderImagePreview(data) {
    const {resref, data: imgData} = data;
    if (imgData.error) return `<p class="text-red-400">${imgData.error}</p>`;
    const url = `${API_BASE}/image/${resref}.${data.restype}`;
    return `
        <div class="mb-2 text-sm text-gray-400">${imgData.width}x${imgData.height} - ${imgData.format}</div>
        <img src="${url}" class="max-w-full max-h-96 border bg-gray-700 rounded" onerror="this.src='data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 width=%22100%22 height=%22100%22><text x=%2250%%25%22 y=%2250%%22 dominant-baseline=%22middle%22 text-anchor=%22middle%22 fill=%22%23666%22>${imgData.format} Preview</text></svg>'">
    `;
}

function renderMDLPreview(data) {
    const {resref, data: mdlData} = data;
    if (mdlData.error) return `<p class="text-red-400">${mdlData.error}</p>`;
    let html = `<div class="mb-2 text-sm text-gray-400">Model: ${mdlData.reference_count || 0} bitmap reference(s)</div>`;
    if (mdlData.bitmaps && mdlData.bitmaps.length > 0) {
        html += '<table class="w-full text-sm"><tr><th class="text-left border-b border-gray-600 pb-1 text-gray-400">Slot</th><th class="text-left border-b border-gray-600 pb-1 text-gray-400">Texture</th></tr>';
        mdlData.bitmaps.forEach(b => {
            html += `<tr><td class="border-b border-gray-600 py-1 text-gray-300">${b.slot}</td><td class="border-b border-gray-600 py-1 text-blue-400">${b.resref}.tga</td></tr>`;
        });
        html += '</table>';
    }
    return html;
}

function renderPLTPreview(data) {
    const {resref, data: pltData} = data;
    if (pltData.error) return `<p class="text-red-400">${pltData.error}</p>`;
    let html = `<div class="mb-2 text-sm text-gray-400">${pltData.channel_count} tint channel(s)</div>`;
    if (pltData.channels && pltData.channels.length > 0) {
        html += '<table class="w-full text-sm"><tr><th class="text-left border-b border-gray-600 pb-1 text-gray-400">Channel</th><th class="text-left border-b border-gray-600 pb-1 text-gray-400">Color</th><th class="text-left border-b border-gray-600 pb-1 text-gray-400">Intensity</th></tr>';
        pltData.channels.forEach(c => {
            html += `<tr><td class="border-b border-gray-600 py-1 text-gray-300">${c.channel}</td><td class="border-b border-gray-600 py-1 text-gray-300">${c.color}</td><td class="border-b border-gray-600 py-1 text-gray-300">${c.intensity}</td></tr>`;
        });
        html += '</table>';
    }
    return html;
}

function renderAudioPreview(data) {
    const {resref, data: audioData} = data;
    const url = audioData.url || '';
    return `
        <div class="mb-2 text-sm text-gray-400">Audio: ${audioData.audio_type.toUpperCase()}</div>
        <audio controls preload="none" class="w-full">
            <source src="${url}" type="audio/${audioData.audio_type}">
            Your browser does not support the audio element.
        </audio>
    `;
}

function renderReferences(data) {
    const container = document.getElementById('references-content');
    if (!data.references || data.references.length === 0) {
        container.innerHTML = '<p class="text-gray-400">No references found</p>';
        return;
    }
    let html = '<table class="w-full text-sm"><tr><th class="text-left border-b border-gray-600 pb-1 text-gray-400">Type</th><th class="text-left border-b border-gray-600 pb-1 text-gray-400">Reference</th></tr>';
    data.references.forEach(r => {
        html += `<tr><td class="border-b border-gray-600 py-1 text-gray-300">${r.restype || 'unknown'}</td><td class="border-b border-gray-600 py-1 text-gray-300">${r.resref || r}</td></tr>`;
    });
    html += '</table>';
    container.innerHTML = html;
}