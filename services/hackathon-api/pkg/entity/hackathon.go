package entity

import (
	"encoding/json"
	"regexp"
	"strconv"
	"strings"
	"time"
)

// Hackathon keeps the original v1 listing fields and adds nullable enrichment
// fields. Optional values are pointers so a missing source value is not confused
// with a real zero value.
type Hackathon struct {
	ID              string    `json:"id"`
	Title           string    `json:"title"`
	Platform        string    `json:"platform"`
	Mode            string    `json:"mode"`
	Location        string    `json:"location"`
	Country         string    `json:"country"`
	StartDate       time.Time `json:"start_date"`
	EndDate         time.Time `json:"end_date"`
	RegistrationEnd time.Time `json:"registration_end"`
	URL             string    `json:"url"`
	PrizePool       string    `json:"prize_pool,omitempty"`
	Tags            []string  `json:"tags,omitempty"`

	ExternalID        *string              `json:"external_id"`
	Slug              *string              `json:"slug"`
	OrganizationID    *string              `json:"organization_id"`
	OrganizerName     *string              `json:"organizer_name"`
	OrganizerWebsite  *string              `json:"organizer_website"`
	DescriptionHTML   *string              `json:"description_html"`
	DescriptionText   *string              `json:"description_text"`
	Summary           *string              `json:"summary"`
	Sections          []DescriptionSection `json:"sections"`
	RegistrationStart *time.Time           `json:"registration_start"`
	SourceUpdatedAt   *time.Time           `json:"source_updated_at"`
	Venue             *string              `json:"venue"`
	Address           *string              `json:"address"`
	City              *string              `json:"city"`
	State             *string              `json:"state"`
	Latitude          *float64             `json:"latitude"`
	Longitude         *float64             `json:"longitude"`
	MapURL            *string              `json:"map_url"`
	Eligibility       *string              `json:"eligibility"`
	MinTeamSize       *int                 `json:"min_team_size"`
	MaxTeamSize       *int                 `json:"max_team_size"`
	ParticipationType *string              `json:"participation_type"`
	Format            *string              `json:"format"`
	Rounds            []string             `json:"rounds"`
	Tracks            []string             `json:"tracks"`
	ProblemStatements []string             `json:"problem_statements"`
	Prizes            []Prize              `json:"prizes"`
	Benefits          []string             `json:"benefits"`
	RegistrationOpen  *bool                `json:"registration_open"`
	RegistrationURL   *string              `json:"registration_url"`
	BannerURL         *string              `json:"banner_url"`
	LogoURL           *string              `json:"logo_url"`
	ContactEmail      *string              `json:"email"`
	Website           *string              `json:"website"`
	SocialLinks       map[string]string    `json:"social_links"`
	ExtractionStatus  *string              `json:"extraction_status"`
	FieldsExtracted   []string             `json:"fields_extracted"`
	FieldsMissing     []string             `json:"fields_missing"`
	ExtractionErrors  []string             `json:"extraction_errors"`
	LastExtractedAt   *time.Time           `json:"last_extracted_at"`
	SourceData        json.RawMessage      `json:"raw_data"`
	SourceURL         *string              `json:"source_url"`
	Sources           []SourceReference    `json:"sources"`
	// Report-shaped aliases supplement (and do not replace) the original v1 fields.
	EventURL             *string           `json:"event_url"`
	EventStartDate       *time.Time        `json:"event_start_date"`
	EventEndDate         *time.Time        `json:"event_end_date"`
	Organizer            *string           `json:"organizer"`
	RegistrationDeadline *time.Time        `json:"registration_deadline"`
	TeamSize             *string           `json:"team_size"`
	PrizePoolDetails     *PrizePoolSummary `json:"prize_pool_details"`
}

type DescriptionSection struct {
	Heading string   `json:"heading"`
	Content []string `json:"content"`
}

type Prize struct {
	Name        string  `json:"name"`
	Value       *string `json:"value"`
	Description *string `json:"description"`
}

type PrizePoolSummary struct {
	TotalPrizePool *string      `json:"total_prize_pool"`
	Distribution   []PrizeAward `json:"distribution"`
}

type PrizeAward struct {
	Position string   `json:"position"`
	Amount   *float64 `json:"amount"`
}

var moneyValue = regexp.MustCompile(`(?i)^\s*(?:₹|rs\.?|inr)?\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(?:₹|rs\.?|inr)?\s*$`)

func (p PrizePoolSummary) MarshalJSON() ([]byte, error) {
	var total interface{}
	if p.TotalPrizePool != nil {
		if match := moneyValue.FindStringSubmatch(strings.TrimSpace(*p.TotalPrizePool)); len(match) == 2 {
			if value, err := strconv.ParseFloat(strings.ReplaceAll(match[1], ",", ""), 64); err == nil {
				total = value
			}
		}
	}
	return json.Marshal(struct {
		TotalPrizePool interface{}  `json:"total_prize_pool"`
		Distribution   []PrizeAward `json:"distribution"`
	}{TotalPrizePool: total, Distribution: p.Distribution})
}

type SourceReference struct {
	Platform   string          `json:"platform"`
	ExternalID *string         `json:"external_id"`
	URL        *string         `json:"url"`
	RawData    json.RawMessage `json:"raw_data"`
}

func (h *Hackathon) IsIndiaSpecific() bool {
	if strings.EqualFold(h.Country, "India") {
		return true
	}
	indianCities := []string{
		"bangalore", "bengaluru", "delhi", "mumbai", "pune", "hyderabad",
		"chennai", "gurgaon", "gurugram", "noida", "kolkata", "ahmedabad",
		"jaipur", "indore", "chandigarh", "coimbatore", "kochi", "trivandrum",
	}
	loc := strings.ToLower(h.Location)
	if h.City != nil {
		loc += " " + strings.ToLower(*h.City)
	}
	for _, city := range indianCities {
		if strings.Contains(loc, city) {
			return true
		}
	}
	return strings.EqualFold(h.Mode, "online")
}

func (h *Hackathon) HasExpired() bool {
	if h.EndDate.IsZero() {
		return false
	}
	return h.EndDate.Add(24 * time.Hour).Before(time.Now())
}

func (h Hackathon) MarshalJSON() ([]byte, error) {
	type Alias Hackathon
	encoded, err := json.Marshal((*Alias)(&h))
	if err != nil {
		return nil, err
	}
	var fields map[string]interface{}
	if err := json.Unmarshal(encoded, &fields); err != nil {
		return nil, err
	}
	if h.StartDate.IsZero() {
		fields["start_date"] = nil
	} else {
		fields["start_date"] = h.StartDate.Format("2006-01-02")
	}
	if h.EndDate.IsZero() {
		fields["end_date"] = nil
	} else {
		fields["end_date"] = h.EndDate.Format("2006-01-02")
	}
	if h.RegistrationEnd.IsZero() {
		fields["registration_end"] = nil
	} else {
		fields["registration_end"] = h.RegistrationEnd.Format("2006-01-02")
	}
	var prizePool PrizePoolSummary
	if h.PrizePoolDetails != nil {
		prizePool = *h.PrizePoolDetails
		if prizePool.Distribution == nil {
			prizePool.Distribution = []PrizeAward{}
		}
	} else if strings.TrimSpace(h.PrizePool) != "" {
		legacyPrize := strings.TrimSpace(h.PrizePool)
		prizePool = PrizePoolSummary{TotalPrizePool: &legacyPrize, Distribution: []PrizeAward{}}
	} else {
		prizePool = PrizePoolSummary{Distribution: []PrizeAward{}}
	}
	fields["prize_pool"] = prizePool
	if strings.TrimSpace(h.PrizePool) != "" {
		fields["prize_pool_text"] = h.PrizePool
	}
	if h.Location == "" {
		if strings.EqualFold(h.Mode, "online") {
			fields["location"] = "Online"
		} else {
			fields["location"] = "TBA"
		}
	} else {
		fields["location"] = h.Location
	}
	if h.EventURL == nil && h.URL != "" {
		fields["event_url"] = h.URL
	}
	if h.EventStartDate == nil && !h.StartDate.IsZero() {
		fields["event_start_date"] = h.StartDate.Format("2006-01-02")
	}
	if h.EventEndDate == nil && !h.EndDate.IsZero() {
		fields["event_end_date"] = h.EndDate.Format("2006-01-02")
	}
	if h.Organizer == nil && h.OrganizerName != nil {
		fields["organizer"] = *h.OrganizerName
	}
	if h.RegistrationDeadline == nil && !h.RegistrationEnd.IsZero() {
		fields["registration_deadline"] = h.RegistrationEnd.Format("2006-01-02")
	}
	return json.Marshal(fields)
}
