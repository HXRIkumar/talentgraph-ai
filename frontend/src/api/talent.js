/**
 * Talent-intelligence API endpoints.
 * @module api/talent
 */
import api from './client';

export function getAdjacency(present_skills, top_n = 15) {
    return api.post('/talent/adjacency', { present_skills, top_n });
}

export function getTrajectory(present_skills, recent_title = null, top_n = 5) {
    return api.post('/talent/trajectory', { present_skills, recent_title, top_n });
}

export function getSkillGraph(present_skills, target_role = null, top_n = 15) {
    return api.post('/talent/skill-graph', { present_skills, target_role, top_n });
}

export function getFairness() {
    return api.get('/talent/fairness');
}

export function getExplain(scoreId) {
    return api.get(`/talent/explain/${scoreId}`);
}
