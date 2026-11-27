/** Proxy for compute service API calls */

export const config = {
  api: {
    bodyParser: false,
  },
};

// This is a placeholder proxy - actual implementation would forward to compute service
export default async function handler(req: any, res: any) {
  const { path } = req.query;
  const computeUrl = process.env.COMPUTE_API_URL || 'http://localhost:8000';
  
  res.status(501).json({
    error: 'Proxy not implemented in v0.1.0',
    path: Array.isArray(path) ? path.join('/') : path,
    target: `${computeUrl}/${Array.isArray(path) ? path.join('/') : path}`
  });
}