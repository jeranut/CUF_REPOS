/** @odoo-module **/

import { registry } from "@web/core/registry";
import { standardFieldProps } from "@web/views/fields/standard_field_props";
import { useService } from "@web/core/utils/hooks";
import { Component, onWillStart, onMounted, onWillUnmount, useRef, useState } from "@odoo/owl";

// Couleur du marqueur selon l'état de la ligne de tournée.
const STATE_COLORS = {
    a_distribuer: "#f0ad4e", // orange
    distribue: "#5cb85c",    // vert
    absent: "#777777",       // gris
    refuse: "#d9534f",       // rouge
};

const ACTION_TO_STATE = {
    action_marquer_distribue: "distribue",
    action_marquer_absent: "absent",
    action_marquer_refuse: "refuse",
};

function escapeHtml(value) {
    return String(value ?? "").replace(/[&<>"']/g, (c) => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;",
    }[c]));
}

/**
 * Widget de champ (x2many) affichant chaque avis.distribution.ligne comme un
 * marqueur Leaflet.
 *
 * ⚠️ ORDRE DES COORDONNÉES : latitude/longitude sont en WGS84, cohérent avec
 * Google Maps. Leaflet attend L.marker([latitude, longitude]) — JAMAIS
 * [longitude, latitude] (ordre GeoJSON). Toute paire manipulée dans ce
 * fichier respecte donc explicitement l'ordre [lat, lng].
 */
export class DistributionMapWidget extends Component {
    static template = "cuf.DistributionMapWidget";
    static props = { ...standardFieldProps };

    setup() {
        this.orm = useService("orm");
        this.mapContainerRef = useRef("mapContainer");
        this.state = useState({ points: [] });
        // Marqueurs Leaflet indexés par id de ligne (pas par position dans un
        // tableau), pour pouvoir recolorer un point précis après une action
        // rapide sans recharger la carte.
        this.markersByLineId = {};
        this.map = null;
        this.resizeObserver = null;
        // Garantit que _addMarkers() (et donc fitBounds()) ne s'exécute
        // qu'une seule fois, une fois la carte réellement dimensionnée.
        this._markersAdded = false;

        onWillStart(() => this._loadPoints());
        onMounted(async () => {
            console.log("[cuf.DistributionMapWidget] onMounted: start", {
                el: this.mapContainerRef.el,
                windowL: !!window.L,
            });
            // Leaflet est chargé via un <script> externe (CDN, cf.
            // __manifest__.py) en parallèle du bundle JS du webclient : rien
            // ne garantit qu'il soit déjà disponible au montage du composant.
            // On attend activement plutôt que d'abandonner silencieusement.
            const ready = await this._waitForLeaflet();
            console.log("[cuf.DistributionMapWidget] _waitForLeaflet resolved:", ready, {
                el: this.mapContainerRef.el,
            });
            if (!ready) {
                console.error(
                    "cuf.DistributionMapWidget: Leaflet (window.L) indisponible après " +
                    "8s — le CDN https://unpkg.com est probablement inaccessible depuis " +
                    "ce navigateur. Voir __manifest__.py pour vendorer la lib localement."
                );
                return;
            }
            this._renderMap();
            console.log("[cuf.DistributionMapWidget] after _renderMap, this.map =", this.map);

            // Filet de sécurité indépendant du ResizeObserver : le premier
            // callback de celui-ci peut rapporter une taille transitoire
            // (largeur 0) mesurée avant que la mise en page de l'onglet ne
            // soit stabilisée, et ne se redéclenche parfois jamais ensuite.
            // On relit donc la taille réelle nous-mêmes à quelques instants
            // différés après le montage.
            for (const delay of [100, 300, 800, 1500]) {
                setTimeout(() => {
                    if (this.map) {
                        console.log(
                            "[cuf.DistributionMapWidget] invalidateSize (retry +" + delay + "ms), " +
                            "taille conteneur =",
                            this.mapContainerRef.el?.getBoundingClientRect()
                        );
                        this.map.invalidateSize();
                    }
                }, delay);
            }

            if (!this.mapContainerRef.el) {
                console.warn("[cuf.DistributionMapWidget] pas de conteneur, ResizeObserver non attaché");
                return;
            }
            // L'onglet "Carte" peut être caché (display:none) au moment du
            // montage : Leaflet fige alors ses dimensions internes sur 0x0 et
            // ne se corrige jamais tout seul. On observe aussi le conteneur
            // pour forcer un recalcul dès qu'il obtient une taille réelle —
            // et c'est CE moment-là (pas avant) qu'on ajoute les marqueurs :
            // un fitBounds() calculé sur une carte encore à largeur 0 produit
            // une vue invalide qu'invalidateSize() seul ne corrige pas.
            this.resizeObserver = new ResizeObserver((entries) => {
                for (const entry of entries) {
                    const { width, height } = entry.contentRect;
                    console.log("[cuf.DistributionMapWidget] ResizeObserver:", width, height);
                    // On relit la taille réelle sur la frame suivante plutôt
                    // que de se fier à entry.contentRect, qui peut être une
                    // mesure transitoire prise avant la fin de la mise en page.
                    requestAnimationFrame(() => {
                        if (!this.map) {
                            return;
                        }
                        this.map.invalidateSize();
                        const realWidth = this.mapContainerRef.el?.getBoundingClientRect().width || 0;
                        if (!this._markersAdded && realWidth > 0) {
                            this._addMarkers();
                            this._markersAdded = true;
                        }
                    });
                }
            });
            this.resizeObserver.observe(this.mapContainerRef.el);

            // Garde-fou : si l'onglet Carte est déjà actif dès le montage, il
            // n'y a pas de transition 0 → largeur à observer, donc le
            // ResizeObserver peut ne jamais se déclencher utilement. On
            // ajoute alors les marqueurs directement après un délai
            // raisonnable, si ce n'est pas déjà fait.
            setTimeout(() => {
                if (!this._markersAdded && this.map) {
                    console.log(
                        "[cuf.DistributionMapWidget] fallback 2000ms: ajout direct des marqueurs, largeur =",
                        this.mapContainerRef.el?.getBoundingClientRect().width
                    );
                    this._addMarkers();
                    this._markersAdded = true;
                }
            }, 2000);
        });
        onWillUnmount(() => {
            console.log("[cuf.DistributionMapWidget] onWillUnmount");
            if (this.resizeObserver) {
                this.resizeObserver.disconnect();
                this.resizeObserver = null;
            }
            if (this.map) {
                this.map.remove();
                this.map = null;
            }
        });
    }

    get lineIds() {
        const value = this.props.record.data[this.props.name];
        if (!value) {
            return [];
        }
        return value.records.map((r) => r.resId).filter(Boolean);
    }

    async _waitForLeaflet(timeout = 8000, interval = 100) {
        const start = Date.now();
        while (!window.L) {
            if (Date.now() - start > timeout) {
                return false;
            }
            await new Promise((resolve) => setTimeout(resolve, interval));
        }
        return true;
    }

    async _loadPoints() {
        const ids = this.lineIds;
        if (!ids.length) {
            this.state.points = [];
            return;
        }
        this.state.points = await this.orm.read(
            "avis.distribution.ligne",
            ids,
            [
                "latitude", "longitude", "state", "partner_id",
                "fokontany", "quartier", "secteur",
                "amount_total", "coordonnees_suspectes",
            ]
        );
    }

    _renderMap() {
        console.log("[cuf.DistributionMapWidget] _renderMap called", {
            el: this.mapContainerRef.el,
            windowL: !!window.L,
            points: this.state.points.length,
        });
        if (!this.mapContainerRef.el || !window.L) {
            console.warn("[cuf.DistributionMapWidget] _renderMap: early return (pas de conteneur ou pas de L)");
            return;
        }
        this.map = window.L.map(this.mapContainerRef.el);
        console.log("[cuf.DistributionMapWidget] L.map() créé:", this.map);
        // Garde-fou si l'onglet Carte est déjà actif au montage initial (le
        // ResizeObserver ne se déclenche alors pas, la taille étant déjà
        // correcte dès la création — invalidateSize() différé reste sans
        // effet néfaste dans ce cas).
        setTimeout(() => {
            if (this.map) {
                this.map.invalidateSize();
            }
        }, 0);
        window.L.tileLayer(
            "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
            {
                attribution: "Tiles &copy; Esri — Source: Esri, Maxar, Earthstar " +
                    "Geographics, and the GIS User Community",
                maxZoom: 19,
            }
        ).addTo(this.map);

        // _addMarkers() n'est PAS appelé ici : il est reporté jusqu'à
        // confirmation d'une largeur de conteneur réelle (ResizeObserver ou
        // filet de sécurité dans onMounted), pour éviter un fitBounds()
        // calculé sur une carte encore à largeur 0.
    }

    _addMarkers() {
        const containerWidth = this.mapContainerRef.el?.getBoundingClientRect().width;
        console.log("[cuf.DistributionMapWidget] _addMarkers appelé, largeur conteneur =", containerWidth);
        // [lat, lng] pour chaque point retenu — jamais [lng, lat].
        const validLatLngs = [];
        for (const point of this.state.points) {
            const hasCoords = point.latitude && point.longitude;
            if (point.coordonnees_suspectes || !hasCoords) {
                // Coordonnées hors fourchette Madagascar (probable inversion
                // lat/lng) ou absentes : pas de marqueur, cf. badge kanban.
                continue;
            }
            const latLng = [point.latitude, point.longitude]; // [lat, lng]
            const marker = window.L.marker(latLng, { icon: this._makeIcon(point.state) })
                .addTo(this.map);
            marker.bindPopup(this._popupHtml(point));
            marker.on("popupopen", (ev) => this._bindPopupButtons(ev, point));
            this.markersByLineId[point.id] = marker;
            validLatLngs.push(latLng);
        }

        console.log("[cuf.DistributionMapWidget] _addMarkers: total points =",
            this.state.points.length, "| valides =", validLatLngs.length);
        if (validLatLngs.length) {
            this.map.fitBounds(validLatLngs, { padding: [30, 30] });
        } else {
            // Aucun point valide : on centre par défaut sur Fianarantsoa.
            this.map.setView([-21.452, 47.086], 12); // [lat, lng]
        }
    }

    _makeIcon(state) {
        const color = STATE_COLORS[state] || STATE_COLORS.a_distribuer;
        return window.L.divIcon({
            className: "cuf_distribution_marker_pin",
            html: `
                <svg width="32" height="42" viewBox="0 0 32 42"
                     xmlns="http://www.w3.org/2000/svg">
                    <path d="M16 0C7.163 0 0 7.163 0 16c0 11 16 26 16 26s16-15 16-26C32 7.163 24.837 0 16 0z"
                          fill="${color}" stroke="#fff" stroke-width="2"/>
                    <circle cx="16" cy="16" r="6" fill="#fff"/>
                </svg>
            `,
            // La pointe basse de la goutte (pas son centre) doit désigner les
            // coordonnées exactes — comportement standard d'un marqueur GPS.
            iconSize: [32, 42],
            iconAnchor: [16, 42],
            popupAnchor: [0, -38],
        });
    }

    _popupHtml(point) {
        const partnerName = point.partner_id ? point.partner_id[1] : "";
        const fokontanyName = point.fokontany ? point.fokontany[1] : "";
        const adresse = [fokontanyName, point.quartier, point.secteur]
            .filter(Boolean)
            .join(" / ");
        const montant = (point.amount_total || 0).toLocaleString("fr-FR");
        return `
            <div class="cuf_distribution_popup">
                <div><strong>${escapeHtml(partnerName)}</strong></div>
                <div>${escapeHtml(adresse)}</div>
                <div>${montant} Ar</div>
                <div class="cuf_popup_actions">
                    <button data-action="action_marquer_distribue" class="btn btn-sm btn-success">Distribué</button>
                    <button data-action="action_marquer_absent" class="btn btn-sm btn-secondary">Absent</button>
                    <button data-action="action_marquer_refuse" class="btn btn-sm btn-danger">Refusé</button>
                </div>
            </div>
        `;
    }

    _bindPopupButtons(ev, point) {
        const popupEl = ev.popup.getElement();
        if (!popupEl) {
            return;
        }
        popupEl.querySelectorAll("button[data-action]").forEach((btn) => {
            btn.addEventListener("click", async () => {
                const method = btn.dataset.action;
                await this.orm.call("avis.distribution.ligne", method, [point.id]);
                const newState = ACTION_TO_STATE[method];
                point.state = newState;
                const marker = this.markersByLineId[point.id];
                if (marker) {
                    marker.setIcon(this._makeIcon(newState));
                    marker.closePopup();
                }
            });
        });
    }
}

export const distributionMapField = {
    component: DistributionMapWidget,
    supportedTypes: ["one2many", "many2many"],
};

registry.category("fields").add("distribution_map", distributionMapField);
