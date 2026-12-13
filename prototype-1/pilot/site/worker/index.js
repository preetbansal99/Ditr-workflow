import {handleMcp} from "./tools.js";
import {landing} from "./landing.js";

const ditrPilotHeaders = {
  "cache-control":"private, no-store",
  "x-content-type-options":"nosniff",
  "referrer-policy":"no-referrer",
  "content-security-policy":"default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
};

export default {
  async fetch(request, env={}) {
    const p=new URL(request.url).pathname;
    if (p === "/" && request.method === "GET"){
      return new Response(landing,{headers:{...ditrPilotHeaders,"content-type":"text/html; charset=utf-8"}});
    }
    if(p !== "/mcp")return new Response("Not found",{status:404,headers:ditrPilotHeaders});
    if(request.method !== "POST")return new Response("Method not allowed",{status:405,headers:{...ditrPilotHeaders,allow:"POST"}});
    // Trust this header only inside the owner-private OpenAI Sites runtime.
    // This worker never receives real business data or mutates any state.
    const id=request.headers.get("oai-authenticated-user-id");
    if(!id||!/^[A-Za-z0-9_.:~-]{1,256}$/.test(id)||(env.DITR_OWNER_ID && env.DITR_OWNER_ID!==id)){
      return new Response("Owner-private Sites access required",{status:403,headers:ditrPilotHeaders});
    }
    const res=await handleMcp(request);
    const headers=new Headers(res.headers);
    for (const [name,value] of Object.entries(ditrPilotHeaders))headers.set(name,value);
    return new Response(res.body,{status:res.status,headers});
  }
};
