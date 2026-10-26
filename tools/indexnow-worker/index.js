/**
 * IndexNow Cloudflare Worker
 * Auto-pushes URLs to IndexNow on deploy or schedule
 * Triggered via GitHub Actions or scheduled cron
 */

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    
    // CORS headers
    const corsHeaders = {
      'Access-Control-Allow-Origin': '*',
      'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
      'Access-Control-Allow-Headers': 'Content-Type, Authorization',
    };

    if (request.method === 'OPTIONS') {
      return new Response(null, { headers: corsHeaders });
    }

    // Verify auth token
    const authHeader = request.headers.get('Authorization');
    const expectedToken = env.INDEXNOW_AUTH_TOKEN;
    if (!expectedToken || authHeader !== `Bearer ${expectedToken}`) {
      return new Response(JSON.stringify({ error: 'Unauthorized' }), {
        status: 401,
        headers: { ...corsHeaders, 'Content-Type': 'application/json' }
      });
    }

    const path = url.pathname;
    
    // Health check
    if (path === '/health') {
      return new Response(JSON.stringify({ status: 'ok', timestamp: new Date().toISOString() }), {
        headers: { ...corsHeaders, 'Content-Type': 'application/json' }
      });
    }

    // Submit URLs to IndexNow
    if (path === '/submit' && request.method === 'POST') {
      return await submitUrls(request, env, corsHeaders);
    }

    // Bulk submit from sitemap
    if (path === '/submit-sitemap' && request.method === 'POST') {
      return await submitFromSitemap(request, env, corsHeaders);
    }

    // Get pending URLs from KV
    if (path === '/pending' && request.method === 'GET') {
      return await getPendingUrls(env, corsHeaders);
    }

    // Clear pending queue
    if (path === '/clear' && request.method === 'POST') {
      return await clearPendingUrls(env, corsHeaders);
    }

    return new Response(JSON.stringify({ error: 'Not found' }), {
      status: 404,
      headers: { ...corsHeaders, 'Content-Type': 'application/json' }
    });
  }
};

/**
 * Submit URLs to IndexNow API
 */
async function submitUrls(request, env, corsHeaders) {
  try {
    const body = await request.json();
    const { urls, key, keyLocation } = body;

    if (!urls || !Array.isArray(urls) || urls.length === 0) {
      return errorResponse('URLs array required', corsHeaders);
    }
    if (!env.INDEXNOW_KEY) {
      return errorResponse('INDEXNOW_KEY is not configured', corsHeaders);
    }

    const apiKey = env.INDEXNOW_KEY;
    const keyLocationUrl = keyLocation || `https://ibo-ts.com/${apiKey}.txt`;

    const payload = {
      host: 'ibo-ts.com',
      key: apiKey,
      keyLocation: keyLocationUrl,
      urlList: urls.slice(0, 10000) // IndexNow limit: 10k per request
    };

    const response = await fetch('https://api.indexnow.org/indexnow', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json; charset=utf-8' },
      body: JSON.stringify(payload)
    });

    const result = await response.text();
    
    // Store in KV for tracking
    await storeSubmission(env, urls, response.status);

    return new Response(JSON.stringify({
      success: response.ok,
      submitted: urls.length,
      status: response.status,
      response: result
    }), {
      status: response.ok ? 200 : 500,
      headers: { ...corsHeaders, 'Content-Type': 'application/json' }
    });
  } catch (error) {
    return errorResponse(error.message, corsHeaders);
  }
}

/**
 * Submit URLs from sitemap.xml
 */
async function submitFromSitemap(request, env, corsHeaders) {
  try {
    const body = await request.json();
    const sitemapUrl = body.sitemapUrl || 'https://ibo-ts.com/sitemap.xml';
    
    const response = await fetch(sitemapUrl);
    if (!response.ok) {
      return errorResponse(`Failed to fetch sitemap: ${response.status}`, corsHeaders);
    }
    
    const xml = await response.text();
    const urls = extractUrlsFromSitemap(xml);
    
    if (urls.length === 0) {
      return errorResponse('No URLs found in sitemap', corsHeaders);
    }

    // Submit in batches of 10k
    const results = [];
    for (let i = 0; i < urls.length; i += 10000) {
      const batch = urls.slice(i, i + 10000);
      const result = await submitBatch(env, batch);
      results.push({ batch: i / 10000 + 1, ...result });
    }

    return new Response(JSON.stringify({
      success: true,
      totalUrls: urls.length,
      batches: results.length,
      results
    }), {
      headers: { ...corsHeaders, 'Content-Type': 'application/json' }
    });
  } catch (error) {
    return errorResponse(error.message, corsHeaders);
  }
}

/**
 * Extract URLs from sitemap XML
 */
function extractUrlsFromSitemap(xml) {
  const urls = [];
  const urlRegex = /<url>[\s\S]*?<loc>([^<]+)<\/loc>[\s\S]*?<\/url>/g;
  let match;
  while ((match = urlRegex.exec(xml)) !== null) {
    urls.push(match[1].trim());
  }
  return urls;
}

/**
 * Submit batch to IndexNow
 */
async function submitBatch(env, urls) {
  if (!env.INDEXNOW_KEY) {
    return { success: false, status: 0, submitted: 0, error: 'INDEXNOW_KEY is not configured' };
  }

  const apiKey = env.INDEXNOW_KEY;
  const keyLocation = `https://ibo-ts.com/${apiKey}.txt`;
  
  const payload = {
    host: 'ibo-ts.com',
    key: apiKey,
    keyLocation,
    urlList: urls
  };

  const response = await fetch('https://api.indexnow.org/indexnow', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json; charset=utf-8' },
    body: JSON.stringify(payload)
  });

  return {
    success: response.ok,
    status: response.status,
    submitted: urls.length
  };
}

/**
 * Store submission record in KV
 */
async function storeSubmission(env, urls, status) {
  try {
    const key = `indexnow:submissions:${Date.now()}`;
    await env.INDEXNOW_KV.put(key, JSON.stringify({
      timestamp: new Date().toISOString(),
      count: urls.length,
      status,
      urls: urls.slice(0, 100) // Store first 100 for reference
    }, null, 2), { expirationTtl: 86400 * 30 }); // 30 days
  } catch (e) {
    console.error('KV store error:', e);
  }
}

/**
 * Get pending URLs from KV
 */
async function getPendingUrls(env, corsHeaders) {
  try {
    const list = await env.INDEXNOW_KV.list({ prefix: 'indexnow:pending:' });
    const pending = [];
    
    for (const key of list.keys) {
      const value = await env.INDEXNOW_KV.get(key.name);
      if (value) pending.push(JSON.parse(value));
    }
    
    return new Response(JSON.stringify({ pending }), {
      headers: { ...corsHeaders, 'Content-Type': 'application/json' }
    });
  } catch (e) {
    return errorResponse(e.message, corsHeaders);
  }
}

/**
 * Clear pending queue
 */
async function clearPendingUrls(env, corsHeaders) {
  try {
    const list = await env.INDEXNOW_KV.list({ prefix: 'indexnow:pending:' });
    for (const key of list.keys) {
      await env.INDEXNOW_KV.delete(key.name);
    }
    return new Response(JSON.stringify({ success: true, cleared: list.keys.length }), {
      headers: { ...corsHeaders, 'Content-Type': 'application/json' }
    });
  } catch (e) {
    return errorResponse(e.message, corsHeaders);
  }
}

function errorResponse(message, corsHeaders) {
  return new Response(JSON.stringify({ error: message }), {
    status: 400,
    headers: { ...corsHeaders, 'Content-Type': 'application/json' }
  });
}