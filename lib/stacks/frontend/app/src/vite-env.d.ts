/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly VITE_STREAM_FUNCTION_URL: string;
  readonly VITE_REGION: string;
  readonly VITE_IDENTITY_POOL_ID: string;
  readonly VITE_USER_POOL_ID: string;
  readonly VITE_USER_POOL_CLIENT_ID: string;
  readonly VITE_GRAPH_API_URL: string;
  readonly VITE_REST_API_URL: string;
  readonly VITE_STORAGE_BUCKET_NAME: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
