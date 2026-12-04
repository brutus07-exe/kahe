import { useEffect, useState } from 'react';
import { ArrowLeft, ArrowUpRight, CalendarDays, MapPin } from 'lucide-react';
import './discovery.css';

type Prize = { name?: string; value?: string | null; description?: string | null };
type Section = { heading?: string; content?: string[] };
type HackathonDetail = {
  id: string; title?: string; platform?: string; mode?: string; location?: string; country?: string;
  start_date?: string | null; end_date?: string | null; registration_start?: string | null; registration_end?: string | null;
  url?: string; registration_url?: string | null; prize_pool?: string; tags?: string[]; summary?: string | null;
  description_text?: string | null; sections?: Section[]; organizer_name?: string | null; organizer_website?: string | null;
  source_url?: string | null; source_updated_at?: string | null; venue?: string | null; address?: string | null;
  city?: string | null; state?: string | null; latitude?: number | null; longitude?: number | null; map_url?: string | null;
  eligibility?: string | null; min_team_size?: number | null; max_team_size?: number | null; participation_type?: string | null;
  format?: string | null; rounds?: string[]; tracks?: string[]; problem_statements?: string[]; prizes?: Prize[];
  benefits?: string[]; extraction_status?: string | null; fields_extracted?: string[]; fields_missing?: string[];
  extraction_errors?: string[]; last_extracted_at?: string | null;
};
const httpUrl = (raw?: string | null) => { try { const url = new URL(raw || ''); return ['http:', 'https:'].includes(url.protocol) ? url.href : null; } catch { return null; } };
const date = (raw?: string | null) => { if (!raw) return null; const parsed = new Date(raw); return Number.isNaN(parsed.valueOf()) ? null : new Intl.DateTimeFormat(undefined, { dateStyle: 'medium' }).format(parsed); };
function ListSection({ title, items }: { title: string; items?: string[] }) { const valid = items?.filter(item => typeof item === 'string' && item.trim()); return valid?.length ? <section className="panel detail-panel"><h2>{title}</h2><ul>{valid.map((item, index) => <li key={`${item}-${index}`}>{item}</li>)}</ul></section> : null; }
export function HackathonDetailsPage({ id, onBack }: { id: string; onBack: () => void }) {
  const [event, setEvent] = useState<HackathonDetail | null>(null); const [loading, setLoading] = useState(true); const [error, setError] = useState(''); const [notFound, setNotFound] = useState(false);
  useEffect(() => { const controller = new AbortController(); setLoading(true); setError(''); setEvent(null); setNotFound(false);
    fetch(`/api/discovery/hackathons/${encodeURIComponent(id)}`, { credentials: 'same-origin', signal: controller.signal })
      .then(async response => { if (response.status === 404) { setNotFound(true); return null; } if (!response.ok) { const body = await response.json().catch(() => ({})); throw new Error(body.detail || `Could not load event (HTTP ${response.status}).`); } return response.json(); })
      .then(data => { if (data) setEvent(data.event ?? data.data ?? data); }).catch(cause => { if (cause.name !== 'AbortError') setError(cause instanceof Error ? cause.message : 'Unable to load event details.'); }).finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [id]);
  if (loading) return <div className="panel detail-state" role="status">Loading event details…</div>;
  if (notFound) return <div className="panel detail-state"><h2>Event not found</h2><p>This event may have been removed or its link may be incorrect.</p><button className="button-secondary" onClick={onBack}>Back to discovery</button></div>;
  if (error || !event) return <div className="panel detail-state" role="alert"><h2>Event details unavailable</h2><p>{error || 'The event response was empty.'}</p><button className="button-secondary" onClick={onBack}>Back to discovery</button></div>;
  const registration = httpUrl(event.registration_url) || httpUrl(event.url); const source = httpUrl(event.source_url) || httpUrl(event.url); const organizer = httpUrl(event.organizer_website);
  const hasCoordinates = Number.isFinite(event.latitude) && Number.isFinite(event.longitude); const map = httpUrl(event.map_url) || (hasCoordinates ? `https://www.google.com/maps?q=${encodeURIComponent(`${event.latitude},${event.longitude}`)}` : null);
  const location = [event.venue, event.address, event.city, event.state, event.country].filter((part): part is string => Boolean(part?.trim())).join(', ');
  const dateStart = date(event.start_date); const dateEnd = date(event.end_date); const regStart = date(event.registration_start); const regEnd = date(event.registration_end);
  return <div className="hackathon-detail">
    <button className="detail-back" onClick={onBack}><ArrowLeft size={16}/> Back to discovery</button>
    <header className="panel detail-hero"><div><div className="detail-kicker">{event.platform || 'Hackathon'}{event.mode ? ` · ${event.mode}` : ''}</div><h1>{event.title || 'Hackathon details'}</h1>{event.summary && <p>{event.summary}</p>}{event.tags?.length ? <div className="event-tags">{event.tags.map((tag, index) => <span key={`${tag}-${index}`}>{tag}</span>)}</div> : null}</div>{registration && <a className="button-primary" href={registration} target="_blank" rel="noopener noreferrer">Register <ArrowUpRight size={15}/></a>}</header>
    <div className="detail-layout"><div className="detail-main">
      {(event.description_text || event.sections?.length) && <section className="panel detail-panel"><h2>About this event</h2>{event.description_text && <p className="detail-description">{event.description_text}</p>}{event.sections?.filter(section => section.heading || section.content?.length).map((section, index) => <div className="detail-copy-section" key={`${section.heading || 'section'}-${index}`}>{section.heading && <h3>{section.heading}</h3>}{section.content?.filter(Boolean).map((line, lineIndex) => <p key={lineIndex}>{line}</p>)}</div>)}</section>}
      <ListSection title="Problem statements" items={event.problem_statements}/><ListSection title="Tracks" items={event.tracks}/><ListSection title="Rounds" items={event.rounds}/><ListSection title="Benefits" items={event.benefits}/>
      {event.prizes?.length ? <section className="panel detail-panel"><h2>Prizes</h2><div className="detail-prizes">{event.prizes.map((prize, index) => <article key={`${prize.name || 'prize'}-${index}`}><strong>{prize.name}</strong>{prize.value && <span>{prize.value}</span>}{prize.description && <p>{prize.description}</p>}</article>)}</div></section> : event.prize_pool ? <section className="panel detail-panel"><h2>Prizes</h2><p>{event.prize_pool}</p></section> : null}
    </div><aside className="detail-aside">
      <section className="panel detail-panel"><h2>Key dates</h2><dl>{dateStart && <div><dt><CalendarDays size={14}/> Starts</dt><dd>{dateStart}</dd></div>}{dateEnd && <div><dt><CalendarDays size={14}/> Ends</dt><dd>{dateEnd}</dd></div>}{regStart && <div><dt>Registration opens</dt><dd>{regStart}</dd></div>}{regEnd && <div><dt>Registration closes</dt><dd>{regEnd}</dd></div>}</dl></section>
      {(event.format || event.participation_type || event.eligibility || event.min_team_size != null || event.max_team_size != null) && <section className="panel detail-panel"><h2>Participation</h2>{event.format && <p><b>Format:</b> {event.format}</p>}{event.participation_type && <p><b>Type:</b> {event.participation_type}</p>}{(event.min_team_size != null || event.max_team_size != null) && <p><b>Team size:</b> {event.min_team_size ?? '—'}{event.max_team_size != null ? `–${event.max_team_size}` : '+'}</p>}{event.eligibility && <p><b>Eligibility:</b> {event.eligibility}</p>}</section>}
      {(location || map) && <section className="panel detail-panel"><h2>Location</h2>{location && <p><MapPin size={14}/> {location}</p>}{map && <a className="detail-text-link" href={map} target="_blank" rel="noopener noreferrer">Open map <ArrowUpRight size={14}/></a>}</section>}
      {(event.organizer_name || organizer || source) && <section className="panel detail-panel"><h2>Organizer & source</h2>{event.organizer_name && <p>{event.organizer_name}</p>}{organizer && <a className="detail-text-link" href={organizer} target="_blank" rel="noopener noreferrer">Organizer website <ArrowUpRight size={14}/></a>}{source && <a className="detail-text-link" href={source} target="_blank" rel="noopener noreferrer">Original listing <ArrowUpRight size={14}/></a>}</section>}
      {(event.extraction_status || event.last_extracted_at || event.source_updated_at || event.fields_extracted?.length || event.fields_missing?.length) && <section className="panel detail-panel"><h2>Listing metadata</h2>{event.extraction_status && <p><b>Extraction:</b> {event.extraction_status}</p>}{date(event.last_extracted_at) && <p><b>Last synced:</b> {date(event.last_extracted_at)}</p>}{date(event.source_updated_at) && <p><b>Source updated:</b> {date(event.source_updated_at)}</p>}{event.fields_extracted?.length ? <p><b>Available details:</b> {event.fields_extracted.join(', ')}</p> : null}{event.fields_missing?.length ? <p><b>Not provided:</b> {event.fields_missing.join(', ')}</p> : null}</section>}
    </aside></div>
    {!registration && <div className="detail-note">Registration link not available.</div>}
  </div>;
}
