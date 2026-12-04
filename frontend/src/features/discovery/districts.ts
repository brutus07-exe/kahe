import districtDirectory from '../../data/india-states-districts-latest.json';

type DirectoryEntry = { state: string; districts: string[] };
export type DistrictMatch = { status: 'matched'; district: string; state: string };
export type DistrictResolution = DistrictMatch | { status: 'unverified' };
export const ALL_DISTRICTS = '__all_districts__';
const entries = districtDirectory as DirectoryEntry[];
const records = entries.flatMap(({ state, districts }) => districts.map(district => ({ district, state })));
const normalize = (value: string) => value.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
const hasWholePhrase = (text: string, phrase: string) => ` ${normalize(text)} `.includes(` ${normalize(phrase)} `);
const ambiguousNames = new Set(['central', 'east', 'north', 'north east', 'north west', 'old delhi', 'outer north', 'south', 'south east', 'west']);
const matchableRecords = records.filter(record => !ambiguousNames.has(normalize(record.district)));
const cityAliases: Record<string, { district: string; state: string }> = { bangalore: { district: 'Bengaluru Urban', state: 'Karnataka' } };
export function districtKey(match: Pick<DistrictMatch, 'district' | 'state'>) { return `${match.district}||${match.state}`; }
export function matchesDistrictFilter(location: string | null | undefined, filter: string) {
  const result = resolveDistrict(location);
  if (filter === ALL_DISTRICTS) return true;
  return result.status === 'matched' && districtKey(result) === filter;
}
export function resolveDistrict(location?: string | null): DistrictResolution {
  if (!location?.trim()) return { status: 'unverified' };
  const stateMentions = entries.filter(({ state }) => hasWholePhrase(location, state));
  const candidateKeys = new Map<string, DistrictMatch>();
  for (const record of matchableRecords) if (hasWholePhrase(location, record.district)) candidateKeys.set(districtKey(record), { status: 'matched', ...record });
  let candidates = [...candidateKeys.values()];
  if (candidates.length > 1 && stateMentions.length === 1) candidates = candidates.filter(candidate => normalize(candidate.state) === normalize(stateMentions[0].state));
  if (candidates.length === 1) return candidates[0];
  if (candidates.length > 1) return { status: 'unverified' };
  for (const [alias, destination] of Object.entries(cityAliases)) {
    if (!hasWholePhrase(location, alias)) continue;
    if (records.some(record => normalize(record.district) === normalize(destination.district) && normalize(record.state) === normalize(destination.state))) return { status: 'matched', ...destination };
  }
  return { status: 'unverified' };
}
