import { describe, expect, it } from 'vitest';
import { ALL_DISTRICTS, districtKey, matchesDistrictFilter, resolveDistrict } from './districts';

describe('resolveDistrict', () => {
  it('resolves an exact district appearing in a longer event venue string', () => { expect(resolveDistrict('Karpagam Academy of Higher Education, Coimbatore')).toEqual({ status: 'matched', district: 'Coimbatore', state: 'Tamil Nadu' }); });
  it('resolves a uniquely mapped city alias', () => { expect(resolveDistrict('Microsoft Office, Bangalore')).toEqual({ status: 'matched', district: 'Bengaluru Urban', state: 'Karnataka' }); });
  it('resolves a unique district name in an event location', () => { expect(resolveDistrict('Microsoft Office Hyderabad')).toEqual({ status: 'matched', district: 'Hyderabad', state: 'Telangana' }); });
  it('uses an explicit state to disambiguate duplicate district names', () => { expect(resolveDistrict('Bilaspur, Himachal Pradesh')).toEqual({ status: 'matched', district: 'Bilaspur', state: 'Himachal Pradesh' }); });
  it('leaves a duplicated district name without a state unverified', () => { expect(resolveDistrict('Bilaspur')).toEqual({ status: 'unverified' }); });
  it.each(['Nitte, Karnataka, India', 'Online', 'Remote', 'TBA', 'Virtual', null, ''])('does not infer a district from %s', location => { expect(resolveDistrict(location)).toEqual({ status: 'unverified' }); });
  it('retains unknown locations with all districts selected', () => { expect(matchesDistrictFilter('Nitte, Karnataka, India', ALL_DISTRICTS)).toBe(true); });
  it('keeps unknown locations in All districts but excludes them from a specific district', () => {
    const coimbatore = resolveDistrict('Coimbatore'); expect(coimbatore.status).toBe('matched'); if (coimbatore.status !== 'matched') throw new Error('Expected a known district for this test.');
    expect(matchesDistrictFilter('Karpagam Academy, Coimbatore', districtKey(coimbatore))).toBe(true);
    expect(matchesDistrictFilter('Nitte, Karnataka, India', ALL_DISTRICTS)).toBe(true);
    expect(matchesDistrictFilter('Nitte, Karnataka, India', districtKey(coimbatore))).toBe(false);
  });
});
