export interface AppEnv {
  apiUrl: string;
  region: string;
  userPoolId: string;
  userPoolClientId: string;
  mapName: string;
  placeIndexName: string;
  locationApiKey: string;
}

function readEnv(key: string, fallback = ''): string {
  const value = (import.meta.env as Record<string, string | undefined>)[key];
  return (value ?? fallback).trim();
}

export const env: AppEnv = {
  apiUrl: readEnv('VITE_API_URL').replace(/\/+$/, ''),
  region: readEnv('VITE_REGION', 'ap-southeast-2'),
  userPoolId: readEnv('VITE_USER_POOL_ID'),
  userPoolClientId: readEnv('VITE_USER_POOL_CLIENT_ID'),
  mapName: readEnv('VITE_MAP_NAME', 'paala-map'),
  placeIndexName: readEnv('VITE_PLACE_INDEX_NAME', 'paala-places'),
  locationApiKey: readEnv('VITE_LOCATION_API_KEY'),
};

export const isApiConfigured = Boolean(env.apiUrl);
export const isCognitoConfigured = Boolean(env.userPoolId && env.userPoolClientId);
export const isLocationConfigured = Boolean(env.locationApiKey && env.mapName);
