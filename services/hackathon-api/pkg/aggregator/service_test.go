package aggregator

import (
	"context"
	"encoding/json"
	"errors"
	"testing"
	"time"

	"hackathon-api/pkg/entity"
	"hackathon-api/pkg/fetcher"
)

type fakeFetcher struct {
	name  string
	items []entity.Hackathon
	err   error
}

func (f fakeFetcher) Name() string                                      { return f.name }
func (f fakeFetcher) Fetch(context.Context) ([]entity.Hackathon, error) { return f.items, f.err }

func TestDeduplicateDoesNotMergeByTitleAlone(t *testing.T) {
	items := []entity.Hackathon{
		{ID: "a1", Platform: "devfolio", Title: "Build Day"},
		{ID: "b1", Platform: "devpost", Title: "Build Day"},
	}
	if got := deduplicate(items); len(got) != 2 {
		t.Fatalf("deduplicate merged same-title unrelated events: got %d", len(got))
	}
}

func TestDeduplicateCanonicalURLMergesAndPreservesSources(t *testing.T) {
	organizer := "KAHE"
	a := entity.Hackathon{ID: "a1", Platform: "devfolio", Title: "Build Day", URL: "https://www.example.com/events/1?utm_source=feed", OrganizerName: &organizer}
	b := entity.Hackathon{ID: "b1", Platform: "devpost", Title: "Build Day 2026", URL: "https://example.com/events/1/", DescriptionText: stringPointer("Details")}
	got := deduplicate([]entity.Hackathon{a, b})
	if len(got) != 1 {
		t.Fatalf("deduplicate result count = %d", len(got))
	}
	if len(got[0].Sources) != 2 {
		t.Fatalf("source references = %#v", got[0].Sources)
	}
	if got[0].DescriptionText == nil || *got[0].DescriptionText != "Details" {
		t.Fatalf("rich detail was not merged: %#v", got[0].DescriptionText)
	}
}

func TestGetSnapshotReportsSourceFailureAndSuccessfulZero(t *testing.T) {
	svc := NewService([]fetcher.Fetcher{
		fakeFetcher{name: "devfolio", items: []entity.Hackathon{{ID: "event-1", Platform: "devfolio", Title: "Event", StartDate: time.Now()}}},
		fakeFetcher{name: "unstop", err: errors.New("upstream timeout")},
		fakeFetcher{name: "mlh"},
	})
	snapshot, err := svc.GetSnapshot(context.Background())
	if err != nil {
		t.Fatalf("GetSnapshot() error = %v", err)
	}
	if len(snapshot.Data) != 1 {
		t.Fatalf("event count = %d", len(snapshot.Data))
	}
	statuses := map[string]string{}
	for _, report := range snapshot.Sources {
		statuses[report.Platform] = report.Status
	}
	if statuses["devfolio"] != "success" || statuses["unstop"] != "failed" || statuses["mlh"] != "empty" {
		t.Fatalf("source statuses = %#v", statuses)
	}
}

func TestBackwardCompatibleJSONFieldsRemain(t *testing.T) {
	value, err := json.Marshal(entity.Hackathon{ID: "event-1", Title: "Hack", Platform: "devfolio", Mode: "online", URL: "https://example.com"})
	if err != nil {
		t.Fatalf("Marshal() error = %v", err)
	}
	var got map[string]json.RawMessage
	if err := json.Unmarshal(value, &got); err != nil {
		t.Fatalf("Unmarshal() error = %v", err)
	}
	for _, key := range []string{"id", "title", "platform", "mode", "location", "country", "start_date", "end_date", "registration_end", "url"} {
		if _, ok := got[key]; !ok {
			t.Errorf("missing legacy v1 field %q", key)
		}
	}
	if string(got["location"]) != `"Online"` {
		t.Errorf("legacy location = %s", got["location"])
	}
}

func TestReportAliasesAreNullWhenUnverifiedAndDerivedWhenKnown(t *testing.T) {
	start := time.Date(2026, 12, 4, 0, 0, 0, 0, time.UTC)
	value, err := json.Marshal(entity.Hackathon{ID: "devpost-42", Title: "Build", Platform: "devpost", URL: "https://devpost.com/hackathons/42", StartDate: start})
	if err != nil {
		t.Fatal(err)
	}
	var got map[string]json.RawMessage
	if err := json.Unmarshal(value, &got); err != nil {
		t.Fatal(err)
	}
	if string(got["event_url"]) != `"https://devpost.com/hackathons/42"` {
		t.Fatalf("event_url = %s", got["event_url"])
	}
	if string(got["event_start_date"]) != `"2026-12-04"` {
		t.Fatalf("event_start_date = %s", got["event_start_date"])
	}
	if string(got["event_end_date"]) != `null` {
		t.Fatalf("unknown event_end_date = %s", got["event_end_date"])
	}
	if string(got["prize_pool"]) != `null` {
		t.Fatalf("unknown prize_pool must not be fabricated: %s", got["prize_pool"])
	}
}
