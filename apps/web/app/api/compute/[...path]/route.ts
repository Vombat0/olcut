import { NextRequest, NextResponse } from 'next/server';

export async function GET(request: NextRequest) {
  const path = request.nextUrl.pathname.split('/').slice(4).join('/');
  const computeUrl = process.env.COMPUTE_API_URL || 'http://localhost:8000';
  
  return NextResponse.json({
    error: 'Proxy not implemented in v0.1.0',
    path,
    target: `${computeUrl}/${path}`
  }, { status: 501 });
}

export async function POST(request: NextRequest) {
  const path = request.nextUrl.pathname.split('/').slice(4).join('/');
  const computeUrl = process.env.COMPUTE_API_URL || 'http://localhost:8000';
  
  return NextResponse.json({
    error: 'Proxy not implemented in v0.1.0',
    path,
    target: `${computeUrl}/${path}`
  }, { status: 501 });
}