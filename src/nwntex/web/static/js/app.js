document.addEventListener('DOMContentLoaded', function() {
    console.log('NWN Upscaler Web App loaded');
});

function showToast(message, type) {
    const toast = document.createElement('div');
    toast.className = 'fixed bottom-4 right-4 p-4 rounded shadow-lg text-white ' + (type === 'error' ? 'bg-red-500' : 'bg-blue-500');
    toast.textContent = message;
    document.body.appendChild(toast);
    setTimeout(() => toast.remove(), 3000);
}