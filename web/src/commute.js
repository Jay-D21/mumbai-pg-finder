// Browser-side Mumbai / Thane / Navi Mumbai commute calculator for any chosen office location.

export const DEFAULT_OFFICE = {
  id: 'powai',
  label: 'Powai',
  name: 'Supreme Business Park, Powai',
  lat: 19.110788,
  lng: 72.9081774,
};

export const OFFICE_PRESETS = [
  DEFAULT_OFFICE,
  { id: 'seepz', label: 'SEEPZ', name: 'SEEPZ / MIDC, Andheri East', lat: 19.1243, lng: 72.8746 },
  { id: 'vikhroli', label: 'Vikhroli', name: 'Godrej One, Vikhroli', lat: 19.0992, lng: 72.9195 },
  { id: 'bkc', label: 'BKC', name: 'BKC (Bandra Kurla Complex)', lat: 19.0653, lng: 72.8681 },
  { id: 'airoli', label: 'Airoli Mindspace', name: 'Mindspace, Airoli', lat: 19.1568, lng: 72.9964 },
  { id: 'thane-wagle', label: 'Thane Wagle', name: 'Wagle Estate, Thane West', lat: 19.1932, lng: 72.9489 },
  { id: 'goregaon', label: 'Goregaon E', name: 'Nesco / Commerz, Goregaon East', lat: 19.1510, lng: 72.8520 },
  { id: 'malad', label: 'Malad Mindspace', name: 'Mindspace, Malad West', lat: 19.1866, lng: 72.8364 },
  { id: 'lower-parel', label: 'Lower Parel', name: 'Lower Parel / Peninsula', lat: 19.0005, lng: 72.8300 },
  { id: 'nariman', label: 'Nariman Pt', name: 'Nariman Point / Churchgate', lat: 18.9281, lng: 72.8235 },
  { id: 'vashi', label: 'Vashi', name: 'Vashi Infotech Park', lat: 19.0651, lng: 72.9985 },
  { id: 'belapur', label: 'Belapur', name: 'CBD Belapur / Kharghar', lat: 19.0186, lng: 73.0394 },
];

// [name, lat, lng, line]
const STATIONS = [
  ['Kalyan', 19.2353, 73.1305, 'Central'],
  ['Dombivli', 19.2183, 73.0867, 'Central'],
  ['Diva', 19.1886, 73.0419, 'Central'],
  ['Mumbra', 19.1905, 73.0232, 'Central'],
  ['Thane', 19.1860, 72.9759, 'Central'],
  ['Kalwa', 19.1965, 72.9949, 'Central'],
  ['Mulund', 19.1726, 72.9565, 'Central'],
  ['Nahur', 19.1544, 72.9465, 'Central'],
  ['Bhandup', 19.1426, 72.9378, 'Central'],
  ['Kanjurmarg', 19.1283, 72.9284, 'Central'],
  ['Vikhroli', 19.1112, 72.9277, 'Central'],
  ['Ghatkopar', 19.0867, 72.9081, 'Central / Metro 1'],
  ['Vidyavihar', 19.0796, 72.8975, 'Central'],
  ['Kurla', 19.0652, 72.8796, 'Central / Harbour'],
  ['Sion', 19.0462, 72.8632, 'Central'],
  ['Matunga', 19.0273, 72.8501, 'Central'],
  ['Dadar', 19.0178, 72.8432, 'Central / Western'],
  ['Byculla', 18.9765, 72.8328, 'Central'],
  ['CSMT', 18.9398, 72.8355, 'Central / Harbour'],
  ['Lower Parel', 18.9955, 72.8303, 'Western / Aqua 3'],
  ['Mumbai Central', 18.9690, 72.8193, 'Western'],
  ['Grant Road', 18.9632, 72.8161, 'Western'],
  ['Marine Lines', 18.9442, 72.8239, 'Western'],
  ['Churchgate', 18.9354, 72.8273, 'Western / Aqua 3'],
  ['Airoli', 19.1586, 72.9993, 'Trans-Harbour'],
  ['Rabale', 19.1369, 73.0014, 'Trans-Harbour'],
  ['Ghansoli', 19.1173, 73.0029, 'Trans-Harbour'],
  ['Kopar Khairane', 19.1030, 73.0110, 'Trans-Harbour'],
  ['Turbhe', 19.0758, 73.0170, 'Trans-Harbour'],
  ['Vashi', 19.0633, 72.9988, 'Harbour / Trans-Harbour'],
  ['Sanpada', 19.0626, 73.0096, 'Harbour'],
  ['Juinagar', 19.0558, 73.0174, 'Harbour'],
  ['Nerul', 19.0338, 73.0182, 'Harbour'],
  ['Seawoods', 19.0221, 73.0186, 'Harbour'],
  ['CBD Belapur', 19.0186, 73.0394, 'Harbour'],
  ['Kharghar', 19.0258, 73.0596, 'Harbour'],
  ['Panvel', 18.9904, 73.1205, 'Harbour'],
  ['Chembur', 19.0623, 72.9006, 'Harbour'],
  ['Tilak Nagar', 19.0672, 72.8902, 'Harbour'],
  ['Wadala Road', 19.0156, 72.8588, 'Harbour'],
  ['Asalpha', 19.0970, 72.8965, 'Metro 1'],
  ['Jagruti Nagar', 19.0920, 72.9016, 'Metro 1'],
  ['Saki Naka', 19.1038, 72.8878, 'Metro 1'],
  ['Marol Naka', 19.1086, 72.8797, 'Metro 1 / Aqua 3'],
  ['Airport Road', 19.1104, 72.8712, 'Metro 1'],
  ['Chakala', 19.1112, 72.8615, 'Metro 1'],
  ['Western Express Highway', 19.1156, 72.8562, 'Metro 1'],
  ['Andheri', 19.1197, 72.8464, 'Metro 1 / Western'],
  ['Azad Nagar', 19.1268, 72.8359, 'Metro 1'],
  ['DN Nagar', 19.1303, 72.8286, 'Metro 1 / Metro 2A'],
  ['Versova', 19.1306, 72.8213, 'Metro 1'],
  ['Aarey JVLR', 19.1320, 72.8758, 'Aqua 3 / Metro 7'],
  ['SEEPZ', 19.1225, 72.8746, 'Aqua 3'],
  ['MIDC Andheri', 19.1170, 72.8768, 'Aqua 3'],
  ['CSMIA T2', 19.0992, 72.8745, 'Aqua 3'],
  ['Santacruz Metro', 19.0823, 72.8473, 'Aqua 3'],
  ['Bandra Colony', 19.0672, 72.8511, 'Aqua 3'],
  ['BKC', 19.0626, 72.8617, 'Aqua 3'],
  ['Worli Aqua', 19.0056, 72.8189, 'Aqua 3'],
  ['Jogeshwari', 19.1361, 72.8490, 'Western / Metro 7'],
  ['Goregaon', 19.1646, 72.8493, 'Western / Metro 7'],
  ['Malad', 19.1867, 72.8489, 'Western / Metro 2A'],
  ['Kandivali', 19.2042, 72.8519, 'Western / Metro 2A'],
  ['Borivali', 19.2290, 72.8573, 'Western / Metro 7'],
  ['Dahisar', 19.2496, 72.8594, 'Western / Metro 7'],
  ['Mira Road', 19.2813, 72.8562, 'Western'],
  ['Bhayandar', 19.3114, 72.8527, 'Western'],
  ['Vasai Road', 19.3822, 72.8322, 'Western'],
  ['Virar', 19.4552, 72.8119, 'Western'],
  ['Santacruz', 19.0819, 72.8417, 'Western'],
  ['Bandra', 19.0544, 72.8402, 'Western / Harbour'],
];

export function distM(lat1, lng1, lat2, lng2) {
  const mLat = 111320;
  const mLng = mLat * Math.cos((((lat1 + lat2) / 2) * Math.PI) / 180);
  return Math.hypot((lng1 - lng2) * mLng, (lat1 - lat2) * mLat);
}

const legMin = (dM) => (dM <= 700 ? (dM / 1000 / 4.5) * 60 : (dM / 1000 / 17.5) * 60 + 3);
const shareLine = (a, b) => a.split(' / ').some((x) => b.split(' / ').includes(x));

export function isDefaultOffice(office) {
  return office && Math.abs(office.lat - DEFAULT_OFFICE.lat) < 1e-4 && Math.abs(office.lng - DEFAULT_OFFICE.lng) < 1e-4;
}

export function recomputeCommutes(pgs, office) {
  const useBase = isDefaultOffice(office);
  const gateways = useBase ? [] : STATIONS
    .map(([name, lat, lng, line]) => ({ name, lat, lng, line, d: distM(office.lat, office.lng, lat, lng) }))
    .filter((s) => s.d <= 6000)
    .sort((a, b) => a.d - b.d)
    .slice(0, 6);

  for (const pg of pgs) {
    if (!pg._baseCommute) {
      pg._baseCommute = {
        commute_min: pg.commute_min,
        commute_drive_min: pg.commute_drive_min,
        commute_transit_min: pg.commute_transit_min,
        commute_transit_via: pg.commute_transit_via,
        commute_mode: pg.commute_mode,
        road_km: pg.road_km,
        straight_km: pg.straight_km,
        directions_office: pg.directions_office,
      };
    }
    if (useBase) {
      Object.assign(pg, pg._baseCommute);
      continue;
    }

    const straightKm = distM(pg.lat, pg.lng, office.lat, office.lng) / 1000;
    const roadKm = Math.round(straightKm * 1.38 * 10) / 10;
    const driveMin = Math.round((roadKm / 22.5) * 60 + 5);

    // Transit: nearest station within 3.5 km -> best destination gateway station
    let nearestStn = null;
    for (const [name, lat, lng, line] of STATIONS) {
      const d = distM(pg.lat, pg.lng, lat, lng);
      if (d <= 3500 && (!nearestStn || d < nearestStn.d)) nearestStn = { name, lat, lng, line, d };
    }

    let trMin = null;
    let trVia = null;
    if (nearestStn && gateways.length) {
      const firstMile = legMin(nearestStn.d);
      for (const gw of gateways) {
        const railKm = distM(nearestStn.lat, nearestStn.lng, gw.lat, gw.lng) / 1000;
        const rideMin = nearestStn.name === gw.name ? 0 : (railKm / 32) * 60 + 2 + (shareLine(nearestStn.line, gw.line) ? 0 : 7);
        const tot = Math.round(firstMile + 5 + rideMin + legMin(gw.d));
        if (trMin == null || tot < trMin) {
          trMin = tot;
          trVia = nearestStn.name === gw.name ? `${nearestStn.name} (${nearestStn.line})` : `${nearestStn.name} → ${gw.name}`;
        }
      }
    }

    pg.straight_km = Math.round(straightKm * 10) / 10;
    pg.road_km = roadKm;
    pg.commute_drive_min = driveMin;
    pg.commute_transit_min = trMin;
    pg.commute_transit_via = trVia;
    if (trMin != null && trMin < driveMin) {
      pg.commute_min = trMin;
      pg.commute_mode = 'transit';
    } else {
      pg.commute_min = driveMin;
      pg.commute_mode = 'drive';
    }
    pg.directions_office = `https://www.google.com/maps/dir/?api=1&origin=${pg.lat},${pg.lng}&destination=${office.lat},${office.lng}&travelmode=driving`;
  }
}
