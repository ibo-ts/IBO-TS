import { proxyToApi, type Env } from "../_shared/proxy";

export const onRequest = ({ request, env }: { request: Request; env: Env }) =>
  proxyToApi(request, env);
