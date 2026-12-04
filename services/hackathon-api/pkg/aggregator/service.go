package aggregator

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"net/url"
	"os"
	"sort"
	"strings"
	"sync"
	"time"

	"hackathon-api/pkg/entity"
	"hackathon-api/pkg/fetcher"

	"github.com/patrickmn/go-cache"
)

type SourceReport struct {
	Platform          string     `json:"platform"`
	Status            string     `json:"status"`
	EventsDiscovered  int        `json:"events_discovered"`
	EventsEnriched    int        `json:"events_enriched"`
	FailedExtractions int        `json:"failed_extractions"`
	ErrorMessage      *string    `json:"error_message"`
	DurationMS        int64      `json:"duration_ms"`
	LastSuccessAt     *time.Time `json:"last_successful_sync"`
}

type Snapshot struct {
	Data        []entity.Hackathon `json:"data"`
	Sources     []SourceReport     `json:"sources"`
	GeneratedAt time.Time          `json:"generated_at"`
}

type Service struct {
	fetchers []fetcher.Fetcher
	cache    *cache.Cache
	mu       sync.Mutex
}

func NewService(fetchers []fetcher.Fetcher) *Service {
	ttl := 15 * time.Minute
	if raw := strings.TrimSpace(os.Getenv("HACKATHON_CACHE_TTL_SECONDS")); raw != "" {
		if seconds, err := time.ParseDuration(raw + "s"); err == nil && seconds > 0 {
			ttl = seconds
		}
	}
	return &Service{fetchers: fetchers, cache: cache.New(ttl, 2*ttl)}
}

// GetSnapshot fetches all sources at most once per cache window and retains
// source failures in the response instead of silently discarding them.
func (s *Service) GetSnapshot(ctx context.Context) (Snapshot, error) {
	if found, ok := s.cache.Get("snapshot"); ok {
		if snap, valid := found.(Snapshot); valid {
			return snap, nil
		}
	}
	s.mu.Lock()
	defer s.mu.Unlock()
	if found, ok := s.cache.Get("snapshot"); ok {
		if snap, valid := found.(Snapshot); valid {
			return snap, nil
		}
	}
	if err := ctx.Err(); err != nil {
		return Snapshot{}, err
	}

	type result struct {
		items  []entity.Hackathon
		report SourceReport
	}
	results := make(chan result, len(s.fetchers))
	limit := 4
	semaphore := make(chan struct{}, limit)
	var wg sync.WaitGroup
	for _, source := range s.fetchers {
		f := source
		wg.Add(1)
		go func() {
			defer wg.Done()
			select {
			case semaphore <- struct{}{}:
				defer func() { <-semaphore }()
			case <-ctx.Done():
				errText := ctx.Err().Error()
				results <- result{report: SourceReport{Platform: f.Name(), Status: "failed", ErrorMessage: &errText}}
				return
			}
			started := time.Now()
			timeout := 45 * time.Second
			if raw := strings.TrimSpace(os.Getenv("HACKATHON_SOURCE_TIMEOUT_SECONDS")); raw != "" {
				if seconds, err := time.ParseDuration(raw + "s"); err == nil && seconds > 0 {
					timeout = seconds
				}
			}
			fetchCtx, cancel := context.WithTimeout(ctx, timeout)
			defer cancel()
			items, err := f.Fetch(fetchCtx)
			report := SourceReport{Platform: f.Name(), EventsDiscovered: len(items), DurationMS: time.Since(started).Milliseconds()}
			for _, item := range items {
				if len(item.FieldsExtracted) > 0 {
					report.EventsEnriched++
				}
				report.FailedExtractions += len(item.ExtractionErrors)
			}
			if err != nil {
				errText := err.Error()
				report.ErrorMessage = &errText
				if len(items) == 0 {
					report.Status = "failed"
				} else {
					report.Status = "partial"
				}
			} else if len(items) == 0 {
				report.Status = "empty"
			} else if report.FailedExtractions > 0 {
				report.Status = "partial"
			} else {
				report.Status = "success"
			}
			if err == nil {
				now := time.Now().UTC()
				report.LastSuccessAt = &now
			}
			results <- result{items: items, report: report}
		}()
	}
	wg.Wait()
	close(results)

	all := make([]entity.Hackathon, 0)
	reports := make([]SourceReport, 0, len(s.fetchers))
	for res := range results {
		all = append(all, res.items...)
		reports = append(reports, res.report)
	}
	unique := deduplicate(all)
	sort.Slice(reports, func(i, j int) bool { return reports[i].Platform < reports[j].Platform })
	snapshot := Snapshot{Data: unique, Sources: reports, GeneratedAt: time.Now().UTC()}
	s.cache.Set("snapshot", snapshot, cache.DefaultExpiration)
	return snapshot, nil
}

func (s *Service) GetHackathons(ctx context.Context, mode, platform string) ([]entity.Hackathon, error) {
	snapshot, err := s.GetSnapshot(ctx)
	if err != nil {
		return nil, err
	}
	return FilterAndSort(snapshot.Data, mode, platform), nil
}

func (s *Service) GetEvent(ctx context.Context, id string) (entity.Hackathon, bool, error) {
	snapshot, err := s.GetSnapshot(ctx)
	if err != nil {
		return entity.Hackathon{}, false, err
	}
	for _, event := range snapshot.Data {
		if event.ID == id || (event.Slug != nil && *event.Slug == id) || (event.ExternalID != nil && *event.ExternalID == id) {
			return event, true, nil
		}
	}
	return entity.Hackathon{}, false, nil
}

func (s *Service) GetSources(ctx context.Context) ([]SourceReport, error) {
	snapshot, err := s.GetSnapshot(ctx)
	return snapshot.Sources, err
}

func (s *Service) GetStats(ctx context.Context) (map[string]interface{}, error) {
	snapshot, err := s.GetSnapshot(ctx)
	if err != nil {
		return nil, err
	}
	platformCounts := make(map[string]int)
	statusCounts := make(map[string]int)
	for _, event := range snapshot.Data {
		platformCounts[event.Platform]++
		if event.ExtractionStatus != nil {
			statusCounts[*event.ExtractionStatus]++
		}
	}
	return map[string]interface{}{"event_count": len(snapshot.Data), "platform_counts": platformCounts, "extraction_status_counts": statusCounts, "sources": snapshot.Sources, "generated_at": snapshot.GeneratedAt}, nil
}

func deduplicate(items []entity.Hackathon) []entity.Hackathon {
	positions := make(map[string]int)
	result := make([]entity.Hackathon, 0, len(items))
	for index, event := range items {
		key := identityKey(event, index)
		if existingIndex, ok := positions[key]; ok {
			mergeEvent(&result[existingIndex], event)
			continue
		}
		if len(event.Sources) == 0 {
			event.Sources = []entity.SourceReference{{Platform: event.Platform, ExternalID: event.ExternalID, URL: stringPointer(event.URL), RawData: event.SourceData}}
		}
		positions[key] = len(result)
		result = append(result, event)
	}
	return result
}

func identityKey(event entity.Hackathon, index int) string {
	if canonical := normalizeURL(event.URL); canonical != "" {
		return "url:" + canonical
	}
	externalID := ""
	if event.ExternalID != nil {
		externalID = strings.TrimSpace(*event.ExternalID)
	}
	if externalID == "" {
		externalID = strings.TrimSpace(event.ID)
	}
	if externalID != "" {
		return "source:" + strings.ToLower(event.Platform) + ":" + externalID
	}
	title := normalizeText(event.Title)
	organizer := ""
	if event.OrganizerName != nil {
		organizer = normalizeText(*event.OrganizerName)
	}
	start, end := "", ""
	if !event.StartDate.IsZero() {
		start = event.StartDate.Format("2006-01-02")
	}
	if !event.EndDate.IsZero() {
		end = event.EndDate.Format("2006-01-02")
	}
	if title != "" && organizer != "" && (start != "" || end != "") {
		return "details:" + title + "|" + organizer + "|" + start + "|" + end
	}
	// Without a stable ID, URL, organizer and event dates, do not merge on title.
	fingerprint, _ := json.Marshal(event)
	sum := sha256.Sum256(append(fingerprint, byte(index)))
	return "unmatched:" + hex.EncodeToString(sum[:])
}

func normalizeURL(raw string) string {
	parsed, err := url.Parse(strings.TrimSpace(raw))
	if err != nil || parsed.Host == "" || (parsed.Scheme != "https" && parsed.Scheme != "http") {
		return ""
	}
	parsed.Scheme = strings.ToLower(parsed.Scheme)
	parsed.Host = strings.ToLower(strings.TrimPrefix(parsed.Host, "www."))
	parsed.Fragment = ""
	parsed.RawQuery = ""
	parsed.Path = strings.TrimRight(parsed.EscapedPath(), "/")
	if parsed.Path == "" {
		parsed.Path = "/"
	}
	return parsed.String()
}

func normalizeText(value string) string {
	return strings.Join(strings.Fields(strings.ToLower(strings.TrimSpace(value))), " ")
}

func mergeEvent(dst *entity.Hackathon, src entity.Hackathon) {
	if len(dst.Sources) == 0 {
		dst.Sources = []entity.SourceReference{{Platform: dst.Platform, ExternalID: dst.ExternalID, URL: stringPointer(dst.URL), RawData: dst.SourceData}}
	}
	if len(src.Sources) > 0 {
		for _, source := range src.Sources {
			dst.Sources = appendSource(dst.Sources, source)
		}
	} else {
		dst.Sources = appendSource(dst.Sources, entity.SourceReference{Platform: src.Platform, ExternalID: src.ExternalID, URL: stringPointer(src.URL), RawData: src.SourceData})
	}
	if dst.ExternalID == nil {
		dst.ExternalID = src.ExternalID
	}
	if dst.OrganizerName == nil {
		dst.OrganizerName = src.OrganizerName
	}
	if dst.OrganizerWebsite == nil {
		dst.OrganizerWebsite = src.OrganizerWebsite
	}
	if dst.DescriptionHTML == nil {
		dst.DescriptionHTML = src.DescriptionHTML
	}
	if dst.DescriptionText == nil {
		dst.DescriptionText = src.DescriptionText
	}
	if dst.Summary == nil {
		dst.Summary = src.Summary
	}
	if len(dst.Sections) == 0 {
		dst.Sections = src.Sections
	}
	if dst.RegistrationStart == nil {
		dst.RegistrationStart = src.RegistrationStart
	}
	if dst.SourceUpdatedAt == nil {
		dst.SourceUpdatedAt = src.SourceUpdatedAt
	}
	if dst.Venue == nil {
		dst.Venue = src.Venue
	}
	if dst.Address == nil {
		dst.Address = src.Address
	}
	if dst.City == nil {
		dst.City = src.City
	}
	if dst.State == nil {
		dst.State = src.State
	}
	if dst.Latitude == nil {
		dst.Latitude = src.Latitude
	}
	if dst.Longitude == nil {
		dst.Longitude = src.Longitude
	}
	if dst.MapURL == nil {
		dst.MapURL = src.MapURL
	}
	if dst.Eligibility == nil {
		dst.Eligibility = src.Eligibility
	}
	if dst.MinTeamSize == nil {
		dst.MinTeamSize = src.MinTeamSize
	}
	if dst.MaxTeamSize == nil {
		dst.MaxTeamSize = src.MaxTeamSize
	}
	if dst.ParticipationType == nil {
		dst.ParticipationType = src.ParticipationType
	}
	if dst.Format == nil {
		dst.Format = src.Format
	}
	if len(dst.Rounds) == 0 {
		dst.Rounds = src.Rounds
	}
	if len(dst.Tracks) == 0 {
		dst.Tracks = src.Tracks
	}
	if len(dst.ProblemStatements) == 0 {
		dst.ProblemStatements = src.ProblemStatements
	}
	if len(dst.Prizes) == 0 {
		dst.Prizes = src.Prizes
	}
	if len(dst.Benefits) == 0 {
		dst.Benefits = src.Benefits
	}
	if dst.RegistrationOpen == nil {
		dst.RegistrationOpen = src.RegistrationOpen
	}
	if dst.RegistrationURL == nil {
		dst.RegistrationURL = src.RegistrationURL
	}
	if dst.BannerURL == nil {
		dst.BannerURL = src.BannerURL
	}
	if dst.LogoURL == nil {
		dst.LogoURL = src.LogoURL
	}
	if dst.ContactEmail == nil {
		dst.ContactEmail = src.ContactEmail
	}
	if dst.Website == nil {
		dst.Website = src.Website
	}
	if dst.SocialLinks == nil {
		dst.SocialLinks = src.SocialLinks
	}
	if dst.FieldsExtracted == nil {
		dst.FieldsExtracted = src.FieldsExtracted
	}
	if dst.FieldsMissing == nil {
		dst.FieldsMissing = src.FieldsMissing
	}
	if dst.ExtractionErrors == nil {
		dst.ExtractionErrors = src.ExtractionErrors
	}
	if dst.ExtractionStatus == nil {
		dst.ExtractionStatus = src.ExtractionStatus
	}
	if dst.LastExtractedAt == nil {
		dst.LastExtractedAt = src.LastExtractedAt
	}
}

func appendSource(list []entity.SourceReference, candidate entity.SourceReference) []entity.SourceReference {
	for _, existing := range list {
		if strings.EqualFold(existing.Platform, candidate.Platform) && pointerValue(existing.ExternalID) == pointerValue(candidate.ExternalID) {
			return list
		}
	}
	return append(list, candidate)
}

func stringPointer(value string) *string {
	if strings.TrimSpace(value) == "" {
		return nil
	}
	return &value
}

func pointerValue(value *string) string {
	if value == nil {
		return ""
	}
	return strings.TrimSpace(*value)
}

func FilterAndSort(items []entity.Hackathon, mode, platform string) []entity.Hackathon {
	var filtered []entity.Hackathon
	now := time.Now().Add(-24 * time.Hour)
	for _, event := range items {
		if !event.EndDate.IsZero() && event.EndDate.Before(now) {
			continue
		}
		if !event.RegistrationEnd.IsZero() && event.RegistrationEnd.Before(now) {
			continue
		}
		if platform != "" {
			match := false
			for _, p := range strings.Split(platform, ",") {
				if strings.EqualFold(strings.TrimSpace(p), event.Platform) {
					match = true
					break
				}
			}
			if !match {
				continue
			}
		}
		if mode != "" && !strings.EqualFold(event.Mode, mode) {
			continue
		}
		if event.StartDate.IsZero() && event.EndDate.IsZero() && event.RegistrationEnd.IsZero() {
			continue
		}
		filtered = append(filtered, event)
	}
	sort.SliceStable(filtered, func(i, j int) bool {
		date := func(event entity.Hackathon) time.Time {
			if !event.StartDate.IsZero() {
				return event.StartDate
			}
			if !event.EndDate.IsZero() {
				return event.EndDate
			}
			return event.RegistrationEnd
		}
		a, b := date(filtered[i]), date(filtered[j])
		if a.Equal(b) {
			return strings.ToLower(filtered[i].Title) < strings.ToLower(filtered[j].Title)
		}
		return a.Before(b)
	})
	return filtered
}
