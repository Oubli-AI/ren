import jwt from 'jsonwebtoken';

async function authenticate(request: NextRequest): Promise<User | null> {
  const BEARER_TOKEN_PREFIX = 'Bearer ';
  const authHeader = request.headers.get('Authorization');
  if (!authHeader?.startsWith(BEARER_TOKEN_PREFIX)) {
    return null;
  }

  try {
    const token = authHeader.substring(BEARER_TOKEN_PREFIX.length);
    const payload = jwt.verify(token, process.env.JWT_SECRET!, { algorithms: ['HS256'] });
    if (typeof payload === 'string' || !payload.sub) {
      return null;
    }
    // The user comes from the verified JWT, not from the request body.
    return { id: payload.sub, name: payload.name ?? payload.sub };
  } catch {
    return null;
  }
}

