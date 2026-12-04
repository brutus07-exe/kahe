package fetcher

import (
	"context"
	"encoding/json"
	"fmt"
	"hackathon-api/pkg/entity"
	"hackathon-api/pkg/extractor"
	"net/http"
	"strings"
	"time"
)

type UnstopFetcher struct{}

func NewUnstopFetcher() *UnstopFetcher {
	return &UnstopFetcher{}
}

func (f *UnstopFetcher) Name() string {
	return "unstop"
}

func (f *UnstopFetcher) Fetch(ctx context.Context) ([]entity.Hackathon, error) {
	url := "https://unstop.com/api/public/opportunity/search-result?opportunity=hackathons&page=1&per_page=200&oppstatus=open"

	req, err := http.NewRequestWithContext(ctx, "GET", url, nil)
	if err != nil {
		return nil, err
	}
	req.Header.Set("User-Agent", GetRandomUserAgent())
	req.Header.Set("Accept", "application/json")

	client := &http.Client{Timeout: 15 * time.Second}
	resp, err := client.Do(req)
	if err != nil {
		return nil, fmt.Errorf("failed to fetch unstop: %w", err)
	}
	defer resp.Body.Close()

	if resp.StatusCode != 200 {
		return nil, fmt.Errorf("unstop returned status: %d", resp.StatusCode)
	}

	type unstopHackathon struct {
		ID             int    `json:"id"`
		OrganizationID int    `json:"organization_id"`
		PublicURL      string `json:"public_url"`
		Details        string `json:"details"`
		RegOpen        string `json:"regn_open"`
		Title          string `json:"title"`
		SEOUrl         string `json:"seo_url"`
		StartDates     string `json:"start_date"`
		EndDates       string `json:"end_date"`
		Region         string `json:"region"`
		Location       string `json:"location"`
	}

	type unstopResponse struct {
		Data struct {
			Data []unstopHackathon `json:"data"`
		} `json:"data"`
	}

	var apiResp unstopResponse
	if err := json.NewDecoder(resp.Body).Decode(&apiResp); err != nil {
		return nil, fmt.Errorf("failed to decode unstop json: %w", err)
	}

	var results []entity.Hackathon
	for _, raw := range apiResp.Data.Data {

		mode := "offline"
		if strings.Contains(strings.ToLower(raw.Location), "online") {
			mode = "online"
		}

		parseDate := func(s string) time.Time {
			if s == "" {
				return time.Time{}
			}
			layouts := []string{
				"2006-01-02 15:04:05",
				time.RFC3339,
				"2006-01-02T15:04:05",
			}
			for _, l := range layouts {
				if t, err := time.Parse(l, s); err == nil {
					return t
				}
			}
			return time.Time{}
		}

		start := parseDate(raw.StartDates)
		end := parseDate(raw.EndDates)

		details, _ := extractor.ExtractHTMLDetails(strings.NewReader(raw.Details))
		h := entity.Hackathon{
			ID:                fmt.Sprintf("unstop-%d", raw.ID),
			Title:             raw.Title,
			Platform:          "unstop",
			URL:               raw.PublicURL,
			OrganizationID:    stringPointer(fmt.Sprint(raw.OrganizationID)),
			DescriptionHTML:   stringPointer(raw.Details),
			DescriptionText:   stringPointer(details.Text),
			Summary:           stringPointer(details.Summary),
			Sections:          details.Sections,
			RegistrationStart: parseSourceDate(raw.RegOpen),
			SourceData:        rawJSON(raw),
			Mode:              mode,
			Location:          raw.Location,
			StartDate:         start,
			EndDate:           end,
		}

		if h.URL == "" {
			h.URL = raw.SEOUrl
		}
		if len(h.URL) > 0 && h.URL[0] == '/' {
			h.URL = "https://unstop.com" + h.URL
		}

		if h.IsIndiaSpecific() {
			results = append(results, h)
		}
	}

	return results, nil
}
