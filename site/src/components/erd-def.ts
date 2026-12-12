// erd-def.ts — the annotated erDiagram, shared by the Mermaid drawing (wide
// screens) and the phone-shaped entity list (640px and below).

export const DEF = `erDiagram
    dim_products {
        string sku PK "Cinderhaven canonical anchor"
        string product_name
        string upc "Consumer GTIN-12"
        string case_gtin14 "NULL in 42pct of Cinderhaven SKUs"
        numeric case_pack_qty
        numeric case_weight_lbs "NULL in CHP-0009 today"
    }
    dim_packaging_levels {
        string sku FK "also PK - composite<br>(sku, packaging_level)"
        string packaging_level PK "each or inner<br>or case or pallet"
        int quantity_per_level
        numeric level_weight_lbs "NULL in CHP-0009"
        numeric level_length_in "NULL in CHP-0009"
        numeric level_width_in "NULL in CHP-0009"
        numeric level_height_in "NULL in CHP-0009"
    }
    dim_gtin_assignments {
        string sku FK "composite PK"
        string packaging_level FK "composite PK"
        string gtin
        string gtin_type "GTIN-12 or GTIN-14 or SSCC"
        int indicator_digit "brand-assigned; no GS1 semantic"
    }
    dim_retailer_attributes {
        string sku FK "composite PK"
        string retailer PK "national mass, club,<br>Distributors A and B, etc."
        string attribute_key PK
        string attribute_value
        string attribute_source
        timestamp last_synced
    }
    syndication_targets {
        string target_id PK
        string target_name "GDSN or 1WorldSync<br>or distributor portal"
        string protocol "GDSN or EDI 832 or API"
    }
    retailer_portals {
        string retailer PK
        string portal_name
        string gtin_level_required "each or case"
        boolean requires_dimensions
    }
    dim_products ||--o{ dim_packaging_levels : "has packaging levels"
    dim_packaging_levels ||--o{ dim_gtin_assignments : "assigned GTINs"
    dim_products ||--o{ dim_retailer_attributes : "has retailer attributes"
    dim_retailer_attributes }o--|| retailer_portals : "consumed by"
    dim_products }o--o{ syndication_targets : "syndicated to"`;
