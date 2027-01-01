import { GET as proxy } from '../../v1/[...path]/route';

export const dynamic = 'force-dynamic';

export function GET(request: Request) {
  return proxy(request, { params: Promise.resolve({ path: ['health', 'ready'] }) });
}
