/**
 * Analysis API endpoints.
 *
 * @module api/analysis
 */

import api from './client';

// The pipeline runs inline on the server and the response body is the finished
// analysis, so this one call has to outlive the client's 30s default. 120s
// matches `proxy_read_timeout` in frontend/nginx.conf, so the browser and the
// proxy give up at the same moment instead of the browser failing a request the
// server is still happily serving.
const ANALYSIS_TIMEOUT_MS = 120_000;

/**
 * Run AI analysis on a resume. Synchronous: resolves with the completed
 * analysis (HTTP 200), not with a receipt.
 *
 * @param {string} resumeId - Resume UUID.
 * @param {string|null} [jobId=null] - Optional job description UUID.
 * @returns {Promise<import('axios').AxiosResponse>} 200 with AnalysisResponse.
 */
export function runAnalysis(resumeId, jobId = null) {
    return api.post(
        '/analysis/run',
        { resume_id: resumeId, job_id: jobId },
        { timeout: ANALYSIS_TIMEOUT_MS },
    );
}

/**
 * Get a single analysis result.
 *
 * @param {string} id - Analysis UUID.
 * @returns {Promise<import('axios').AxiosResponse>} Response with AnalysisResponse.
 */
export function getAnalysisResult(id) {
    return api.get(`/analysis/result/${id}`);
}

/**
 * Get all analyses for the current user.
 *
 * @returns {Promise<import('axios').AxiosResponse>} Response with AnalysisSummary[].
 */
export function getMyAnalyses() {
    return api.get('/analysis/my');
}
