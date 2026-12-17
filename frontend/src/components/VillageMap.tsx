import { useEffect, useRef, useState } from 'react';
import * as maplibregl from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';
import { MapPin, Search } from 'lucide-react';
import { env, isLocationConfigured } from '../config/env';
import { useLanguage } from '../i18n/useLanguage';
import { searchVillagePlaces, type PlaceSearchResult } from '../services/api';
import type { RiskLevel, VillageRisk } from '../types/domain';

interface VillageMapProps {
  villages: VillageRisk[];
  selectedId: string;
  onSelectVillage: (villageId: string) => void;
}

const PIN_COLOR: Record<RiskLevel, string> = {
  FROST: '#DC2626',
  WATCH: '#D97706',
  NONE: '#15803D',
};

const FALLBACK_STYLE: maplibregl.StyleSpecification = {
  version: 8,
  sources: {},
  layers: [
    {
      id: 'background',
      type: 'background',
      paint: {
        'background-color': '#EEF4EC',
      },
    },
  ],
};

function projectToBox(lat: number, lon: number, villages: VillageRisk[]) {
  const lats = villages.map((v) => v.lat);
  const lons = villages.map((v) => v.lon);
  const minLat = Math.min(...lats) - 0.06;
  const maxLat = Math.max(...lats) + 0.06;
  const minLon = Math.min(...lons) - 0.06;
  const maxLon = Math.max(...lons) + 0.06;
  const xPct = ((lon - minLon) / Math.max(0.01, maxLon - minLon)) * 100;
  const yPct = (1 - (lat - minLat) / Math.max(0.01, maxLat - minLat)) * 100;
  return { xPct, yPct };
}

export function VillageMap({ villages, selectedId, onSelectVillage }: VillageMapProps) {
  const { lang, t } = useLanguage();
  const mapContainerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);
  const markersRef = useRef<maplibregl.Marker[]>([]);
  const [mapReady, setMapReady] = useState(false);
  const [webglFailed, setWebglFailed] = useState(false);

  const [query, setQuery] = useState('');
  const [results, setResults] = useState<PlaceSearchResult[]>([]);
  const [searchedOnce, setSearchedOnce] = useState(false);
  const [searching, setSearching] = useState(false);

  useEffect(() => {
    const container = mapContainerRef.current;
    if (!container || webglFailed) return;

    const styleUrl = isLocationConfigured
      ? `https://maps.geo.${encodeURIComponent(env.region)}.amazonaws.com/maps/v0/maps/${encodeURIComponent(env.mapName)}/style-descriptor?key=${encodeURIComponent(env.locationApiKey)}`
      : FALLBACK_STYLE;

    try {
      const map = new maplibregl.Map({
        container,
        style: styleUrl,
        center: [75.78, 29.28],
        zoom: 9.2,
        attributionControl: false,
      });

      map.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'top-right');
      map.on('load', () => setMapReady(true));
      map.on('error', () => {
        // Keep interactive markers even if external tile descriptor fails
        setMapReady(true);
      });

      mapRef.current = map;
      return () => {
        markersRef.current.forEach((m) => m.remove());
        markersRef.current = [];
        map.remove();
        mapRef.current = null;
      };
    } catch {
      setWebglFailed(true);
    }
  }, [webglFailed]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;

    markersRef.current.forEach((m) => m.remove());
    markersRef.current = [];

    villages.forEach((v) => {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.setAttribute('aria-label', `${v.name} ${v.risk}`);
      btn.className =
        'min-h-[44px] min-w-[44px] flex flex-col items-center justify-center focus:outline-none';
      const isSelected = v.villageId === selectedId;
      btn.innerHTML = `
        <span style="background:${PIN_COLOR[v.risk]};border:2px solid #fff;box-shadow:0 2px 6px rgba(0,0,0,0.3);width:${isSelected ? 22 : 16}px;height:${isSelected ? 22 : 16}px;border-radius:9999px;display:block;"></span>
        <span style="margin-top:2px;background:rgba(255,255,255,0.92);color:#0f172a;font-size:11px;font-weight:700;padding:1px 6px;border-radius:6px;white-space:nowrap;border:1px solid #cbd5e1;">${lang === 'hi' ? v.nameHi : v.name} · ${v.adjMinTempC.toFixed(1)}°C</span>
      `;
      btn.addEventListener('click', () => onSelectVillage(v.villageId));

      const marker = new maplibregl.Marker({ element: btn })
        .setLngLat([v.lon, v.lat])
        .addTo(map);
      markersRef.current.push(marker);
    });
  }, [villages, selectedId, lang, mapReady, onSelectVillage]);

  useEffect(() => {
    const map = mapRef.current;
    const selected = villages.find((v) => v.villageId === selectedId);
    if (map && selected) {
      map.flyTo({ center: [selected.lon, selected.lat], zoom: 10.2, duration: 500 });
    }
  }, [selectedId, villages]);

  async function handleSearch(e: React.FormEvent) {
    e.preventDefault();
    setSearching(true);
    try {
      const found = await searchVillagePlaces(query, villages);
      setResults(found);
      setSearchedOnce(true);
      if (found.length === 1 && found[0].villageId) {
        onSelectVillage(found[0].villageId);
      }
    } finally {
      setSearching(false);
    }
  }

  return (
    <div className="space-y-3">
      <form onSubmit={handleSearch} className="flex flex-col sm:flex-row gap-2">
        <div className="relative flex-1">
          <Search
            className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none"
            aria-hidden="true"
          />
          <input
            type="search"
            value={query}
            onChange={(e) => {
              setQuery(e.target.value);
              if (!e.target.value.trim()) {
                setResults([]);
                setSearchedOnce(false);
              }
            }}
            placeholder={t.searchPlaceholder}
            aria-label={t.searchPlaceholder}
            className="w-full min-h-[44px] pl-10 pr-3 rounded-xl border border-slate-300 bg-white text-sm sm:text-base text-slate-900 placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-guard-700"
          />
        </div>
        <button
          type="submit"
          disabled={searching}
          className="min-h-[44px] px-5 rounded-xl bg-guard-900 hover:bg-guard-800 disabled:opacity-60 text-white font-semibold text-sm sm:text-base transition-colors shrink-0"
        >
          {t.searchButton}
        </button>
      </form>

      {searchedOnce && (
        <div className="rounded-xl border border-slate-200 bg-white p-2.5 flex flex-wrap gap-2">
          {results.length === 0 ? (
            <p className="text-sm text-slate-600 px-1.5 py-1">{t.searchNoResults}</p>
          ) : (
            results.map((r) => (
              <button
                key={`${r.label}-${r.lat}`}
                type="button"
                onClick={() => r.villageId && onSelectVillage(r.villageId)}
                className="min-h-[44px] px-3 rounded-lg bg-guard-50 hover:bg-guard-100 text-guard-900 text-sm font-semibold inline-flex items-center gap-1.5 transition-colors"
              >
                <MapPin className="w-4 h-4" aria-hidden="true" />
                <span>{r.label}</span>
              </button>
            ))
          )}
        </div>
      )}

      <div className="relative rounded-2xl border border-slate-200 overflow-hidden bg-[#EEF4EC] h-[300px] sm:h-[360px]">
        {!webglFailed ? (
          <div ref={mapContainerRef} className="w-full h-full" data-testid="maplibre-container" />
        ) : (
          <div
            data-testid="fallback-pin-map"
            className="w-full h-full relative bg-[radial-gradient(#cbd5e1_1px,transparent_1px)] [background-size:20px_20px]"
          >
            {villages.map((v) => {
              const { xPct, yPct } = projectToBox(v.lat, v.lon, villages);
              const active = v.villageId === selectedId;
              return (
                <button
                  key={v.villageId}
                  type="button"
                  onClick={() => onSelectVillage(v.villageId)}
                  style={{ left: `${xPct}%`, top: `${yPct}%` }}
                  className="absolute -translate-x-1/2 -translate-y-1/2 min-h-[44px] min-w-[44px] flex flex-col items-center justify-center focus:outline-none focus-visible:ring-2 focus-visible:ring-guard-800 rounded-lg"
                >
                  <span
                    style={{ backgroundColor: PIN_COLOR[v.risk] }}
                    className={[
                      'rounded-full border-2 border-white shadow transition-transform',
                      active ? 'w-5 h-5 scale-110' : 'w-4 h-4',
                    ].join(' ')}
                  />
                  <span className="mt-0.5 px-1.5 py-0.5 rounded bg-white/95 border border-slate-200 text-[11px] font-bold text-slate-900 whitespace-nowrap shadow-sm">
                    {lang === 'hi' ? v.nameHi : v.name} · {v.adjMinTempC.toFixed(1)}°C
                  </span>
                </button>
              );
            })}
          </div>
        )}

        <div className="absolute bottom-2.5 left-2.5 right-2.5 flex flex-wrap items-center justify-between gap-2 pointer-events-none">
          <div className="pointer-events-auto inline-flex items-center gap-3 px-3 py-1.5 rounded-xl bg-white/95 border border-slate-200 text-xs font-semibold shadow-sm">
            <span className="inline-flex items-center gap-1">
              <span className="w-2.5 h-2.5 rounded-full bg-frost-600" />
              {t.riskLabels.FROST}
            </span>
            <span className="inline-flex items-center gap-1">
              <span className="w-2.5 h-2.5 rounded-full bg-watch-600" />
              {t.riskLabels.WATCH}
            </span>
            <span className="inline-flex items-center gap-1">
              <span className="w-2.5 h-2.5 rounded-full bg-guard-700" />
              {t.riskLabels.NONE}
            </span>
          </div>

          <span className="px-2.5 py-1 rounded-lg bg-white/90 border border-slate-200 text-[11px] font-medium text-slate-700 shadow-sm">
            {isLocationConfigured ? t.mapSourceAws : t.mapSourceFallback}
          </span>
        </div>
      </div>
    </div>
  );
}
