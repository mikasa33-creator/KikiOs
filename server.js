import express from 'express';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const app = express();
const PORT = Number(process.env.PORT) || 3000;
const HOST = '0.0.0.0';

const siteDir = path.join(__dirname, 'website');
const brandingLogoDir = path.join(__dirname, 'branding', 'logo');

app.use('/branding/logo', express.static(brandingLogoDir));
app.use(express.static(siteDir));

app.get('/health', (_req, res) => {
  res.json({ status: 'ok' });
});

app.use((req, res) => {
  if (req.method === 'GET' && !path.extname(req.path)) {
    return res.sendFile(path.join(siteDir, 'index.html'));
  }
  return res.status(404).send('Not Found');
});

app.listen(PORT, HOST, () => {
  console.log(`KikiOS website server running at http://${HOST}:${PORT}`);
});
