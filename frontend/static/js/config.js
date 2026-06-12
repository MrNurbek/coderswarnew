/* ═══════════════════════════════════════════════
   Coders War — Global Config
   ═══════════════════════════════════════════════ */

// Production: nginx /api/ → Daphne (https://coderswar.uz)
// Local dev:  Django to'g'ridan-to'g'ri (har qanday IP:8000)
//             yoki VS Code Live Server (IP:5500) → Django (IP:8000)

const _PROD_HOSTS  = ['coderswar.uz', 'www.coderswar.uz'];
const _DJANGO_PORT = '8000';

const _isProd       = _PROD_HOSTS.includes(window.location.hostname);
// Live Server yoki boshqa frontend server: port 8000 dan farqli, lekin production emas
const _isLiveServer = !_isProd && window.location.port !== '' && window.location.port !== _DJANGO_PORT;

// API manzili:
//   production  → /api  (Nginx /api/ ni Django ga yo'naltiradi)
//   Django port → /api  (bir xil server, nisbiy URL)
//   Live Server → http://HOSTNAME:8000/api  (cross-origin, portlar farqli)
const API_BASE = _isProd
  ? '/api'
  : _isLiveServer
    ? `http://${window.location.hostname}:${_DJANGO_PORT}/api`
    : '/api';

// Sahifa yo'llari — nisbiy yo'llar ishlatiladi (file:// va nginx ikkisida ham ishlaydi)
const ROUTES = {
  login:             'login.html',
  register:          'register.html',
  diagnostic:        'diagnostic.html',
  dashboard:         'dashboard.html',
  mainquest:         'mainquest.html',
  sidequest:         'sidequest.html',
  profile:           'profile.html',
  character:         'character.html',
  teacherDashboard:  'teacher-dashboard.html',
  adminDashboard:    'admin-dashboard.html',
};
