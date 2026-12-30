import axios from 'axios';

const API_BASE = process.env.REACT_APP_API_URL || 'http://127.0.0.1:8000';

const api = axios.create({
  baseURL: API_BASE,
  headers: {
    'Content-Type': 'application/json'
  }
});

// Add token to every request automatically
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// When the login has expired, tell AuthContext so it can log the user out.
export const SESSION_EXPIRED = 'alip:session-expired';

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const isLogin = error.config?.url === '/auth/login';
    if (error.response?.status === 401 && !isLogin) {
      window.dispatchEvent(new Event(SESSION_EXPIRED));
    }
    return Promise.reject(error);
  }
);

// Validation errors arrive as a list of objects, other errors as plain text.
export const getErrorMessage = (error, fallback) => {
  const detail = error?.response?.data?.detail;
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail) && detail[0]?.msg) {
    return detail[0].msg.replace(/^Value error, /, '');
  }
  return fallback;
};

// ─── Auth APIs ─────────────────────────────────────────────
export const registerUser = (data) =>
  api.post('/auth/register', data);

export const loginUser = (data) =>
  api.post('/auth/login', data);

// ─── Disease APIs ──────────────────────────────────────────
export const predictDisease = (formData) =>
  api.post('/disease/predict', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  });

export const getActiveDiseaseScans = (location = 'all') =>
  api.get(`/disease/active-scans/${encodeURIComponent(location)}`);

export const resolveDiseaseScan = (scanId) =>
  api.post(`/disease/scan/${encodeURIComponent(scanId)}/resolve`);

// ─── Weather APIs ──────────────────────────────────────────
export const getWeatherDashboard = (location, crops = null) => {
  const params = crops ? `?crops=${encodeURIComponent(crops)}` : '';
  return api.get(`/weather/dashboard/${encodeURIComponent(location)}${params}`);
};

// ─── Crop APIs ─────────────────────────────────────────────
export const getCropRecommendation = (data) =>
  api.post('/crop/recommend', data);

export const getCropRecommendationManual = (data) =>
  api.post('/crop/recommend/manual', data);

export const getCropRecommendationRegional = (data) =>
  api.post('/crop/recommend/regional', data);
// payload: { location, latitude?, longitude?, season, measured_ph? }

// ─── Market APIs ───────────────────────────────────────────
export const addCropListing = (data) =>
  api.post('/market/listing/add', data);

export const editCropListing = (id, data) =>
  api.patch(`/market/listing/${encodeURIComponent(id)}`, data);

export const getMyListings = () =>
  api.get('/market/listing/mine');

export const getListingGuide = (crop, region) =>
  api.get('/market/listing/guide', { params: { crop, region } });

// action: sold, withdraw, relist or release
export const changeListingStatus = (id, action) =>
  api.post(`/market/listing/${encodeURIComponent(id)}/status/${action}`);

// decision: accept or reject
export const answerBroker = (id, brokerId, decision) =>
  api.post(`/market/listing/${encodeURIComponent(id)}/interest/${encodeURIComponent(brokerId)}/${decision}`);

// filters: crop, state, region, min_price, max_price, sort, page
export const getMarketListings = (filters = {}) =>
  api.get('/market/listings', { params: filters });

export const getMyRequests = () =>
  api.get('/market/listings/requests');

export const sendInterest = (id, data) =>
  api.post(`/market/listings/${encodeURIComponent(id)}/interest`, data);

export const cancelInterest = (id) =>
  api.post(`/market/listings/${encodeURIComponent(id)}/interest/withdraw`);

export const getRegionalSupply = (region) =>
  api.get(`/market/supply/${encodeURIComponent(region)}`);

export const getCropSupply = (crop) =>
  api.get(`/market/supply/crop/${encodeURIComponent(crop)}`);

export const getDemandAnalysis = (region) =>
  api.get(`/market/demand/${region}`);

export const getMarketSummary = () =>
  api.get('/market/summary');

export const getRegions = () =>
  api.get('/market/regions/all');

export const getCrops = () =>
  api.get('/market/crops/all');

// ─── Enhanced Demand Analysis APIs ─────────────────────────
export const getFullDemandAnalysis = (region, crop, supplyKg, params = {}) =>
  api.get(`/market/demand/analysis/${region}/${crop}/${supplyKg}`, { params });

export const getDynamicThreshold = (region, crop) =>
  api.get(`/market/demand/threshold/${region}/${crop}`);

export const getSupplyTrend = (region, crop, supplyHistory) =>
  api.post(`/market/demand/trend/${region}/${crop}`, supplyHistory);

export const getPriceImpact = (region, crop, supplyKg) =>
  api.get(`/market/demand/price-impact/${region}/${crop}/${supplyKg}`);

export const getTransportCost = (region1, region2, quantityKg, truckType = 'medium') =>
  api.get(`/market/demand/transport-cost/${region1}/${region2}/${quantityKg}`, {
    params: { truck_type: truckType }
  });

// ─── Shipment APIs ─────────────────────────────────────────
export const initiateShipment = (data) =>
  api.post('/market/demand/initiate-shipment', data);

export const updateShipmentStatus = (shipmentId, newStatus) =>
  api.patch(`/market/demand/shipment/${shipmentId}/status/${newStatus}`);

export const getMyShipments = (status = null, limit = 20) =>
  api.get('/market/demand/shipments/mine', {
    params: { status, limit }
  });

// ─── Broker Trust APIs ─────────────────────────────────────
export const getBrokerReliability = (brokerId) =>
  api.get(`/market/demand/broker-reliability/${brokerId}`);

export const rateBroker = (data) =>
  api.post('/market/demand/rate-broker', data);

// ─── Profile APIs ──────────────────────────────────────────
export const getMyProfile = () =>
  api.get('/auth/me');

export const updateMyProfile = (data) =>
  api.patch('/auth/me', data);

export default api;

// ─── Notification APIs ─────────────────────────────────────
export const getNotifications = (params) =>
  api.get('/notifications', { params });

export const getUnreadNotifications = () =>
  api.get('/notifications/unread');

export const markNotificationRead = (id) =>
  api.post(`/notifications/${encodeURIComponent(id)}/read`);

// upTo: created_at of the newest notification on the screen
export const markAllNotificationsRead = (upTo) =>
  api.post('/notifications/read-all', null, { params: { up_to: upTo } });
