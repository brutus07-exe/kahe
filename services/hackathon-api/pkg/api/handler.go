package api

import (
	"encoding/json"
	"hackathon-api/pkg/aggregator"
	"net/http"
	"time"

	"github.com/go-chi/chi/v5"
)

type Handler struct {
	service *aggregator.Service
}

func NewHandler(service *aggregator.Service) *Handler {
	return &Handler{service: service}
}

func (h *Handler) GetHackathons(w http.ResponseWriter, r *http.Request) {
	mode := r.URL.Query().Get("mode")
	if mode == "" {
		mode = r.URL.Query().Get("type")
	}
	platform := r.URL.Query().Get("platform")
	data, err := h.service.GetHackathons(r.Context(), mode, platform)
	if err != nil {
		http.Error(w, "Failed to fetch data", http.StatusInternalServerError)
		return
	}
	counts := make(map[string]int)
	for _, event := range data {
		counts[event.Platform]++
	}
	sources, err := h.service.GetSources(r.Context())
	if err != nil {
		http.Error(w, "Failed to fetch source health", http.StatusInternalServerError)
		return
	}
	writeJSON(w, http.StatusOK, map[string]interface{}{
		"status":          "success",
		"count":           len(data),
		"platform_counts": counts,
		"generated_at":    time.Now().Format(time.RFC3339),
		"sources":         sources,
		"data":            data,
	})
}

func (h *Handler) GetSources(w http.ResponseWriter, r *http.Request) {
	sources, err := h.service.GetSources(r.Context())
	if err != nil {
		http.Error(w, "Failed to fetch source health", http.StatusInternalServerError)
		return
	}
	writeJSON(w, http.StatusOK, map[string]interface{}{"status": "success", "sources": sources, "generated_at": time.Now().Format(time.RFC3339)})
}

func (h *Handler) GetStats(w http.ResponseWriter, r *http.Request) {
	stats, err := h.service.GetStats(r.Context())
	if err != nil {
		http.Error(w, "Failed to compute statistics", http.StatusInternalServerError)
		return
	}
	writeJSON(w, http.StatusOK, stats)
}

func (h *Handler) GetHackathon(w http.ResponseWriter, r *http.Request) {
	event, found, err := h.service.GetEvent(r.Context(), chi.URLParam(r, "id"))
	if err != nil {
		http.Error(w, "Failed to fetch event details", http.StatusInternalServerError)
		return
	}
	if !found {
		http.Error(w, "Hackathon not found", http.StatusNotFound)
		return
	}
	writeJSON(w, http.StatusOK, map[string]interface{}{"status": "success", "data": event})
}

func (h *Handler) GetHealth(w http.ResponseWriter, r *http.Request) {
	writeJSON(w, http.StatusOK, map[string]string{"status": "healthy", "time": time.Now().Format(time.RFC3339)})
}

func writeJSON(w http.ResponseWriter, status int, value interface{}) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(status)
	_ = json.NewEncoder(w).Encode(value)
}
