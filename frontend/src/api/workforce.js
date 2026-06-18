/**
 * Workforce-intelligence API endpoints.
 * @module api/workforce
 */
import api from './client';

/** Run the aggregate over the built-in SYNTHETIC résumé set (no upload). */
export function runDemoBatch(name = 'Demo workforce batch (synthetic)', target_role = null) {
    return api.post('/workforce/demo', { name, target_role });
}

/** Upload N résumé PDFs as a batch. `files` is a FileList / File[]. */
export function uploadBatch(files, name = 'Workforce batch', target_role = null) {
    const form = new FormData();
    Array.from(files).forEach((f) => form.append('files', f));
    form.append('name', name);
    if (target_role) form.append('target_role', target_role);
    return api.post('/workforce/batch', form, {
        headers: { 'Content-Type': 'multipart/form-data' },
    });
}

export function getBatch(id) {
    return api.get(`/workforce/batch/${id}`);
}
