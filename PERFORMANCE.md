# Web UI Performance Optimizations

## Summary

This document describes the performance optimizations implemented for the NWN Upscaler web UI.

## Changes

### 1. Caching Layer (`src/nwntex/web/cache.py`)

- **LRUCache**: In-memory LRU cache with TTL support for API responses
- **FolderTreeCache**: Caches paginated folder tree data with configurable TTL (default: 300s)
- **ResourceIndexCache**: Caches resource index lookups
- **Lazy loading**: Only loads and caches requested pages

### 2. Search Indexes (`src/nwntex/web/indexes.py`)

- **Trie-based Prefix Index**: Supports fast prefix matching for character-based searching
- **Inverted Index**: Maps terms (resref, path, restype) to resource IDs
- **SearchIndex**: Unified interface combining both index types
- **Performance**: O(m) prefix search where m is prefix length

### 3. API Endpoints (`src/nwntex/web/routes/viewer.py`)

- **`/viewer/api/folders`**: Now supports pagination via `page` and `page_size` query params
  - Returns pagination metadata: `total`, `total_pages`, `page`, `page_size`
- **`/viewer/api/folders/tree`**: New endpoint returning folder tree structure
- **`/viewer/api/search`**: New endpoint with prefix matching support
  - `q`: Full-text search query
  - `prefix`: Prefix-based search
  - `limit`: Maximum results (default: 100)

### 4. Frontend (`src/nwntex/web/static/js/explorer.js`)

- **Pagination**: Resources loaded in pages of 100 items
- **Infinite scroll**: Loads more resources as user scrolls near bottom
- **Search API integration**: Uses optimized search endpoint instead of client-side filtering
- **Lazy loading**: Only loads visible resources initially

## Performance Improvements

| Metric | Before | After |
|--------|--------|-------|
| Initial load | All resources in memory | 100 resources + lazy load |
| Folder tree | Built on every request | Cached with 5min TTL |
| Search | O(n) client-side | O(m) indexed server-side |
| Memory usage | Grows with resource count | Bounded by page size |

## Usage

### API Examples

```bash
# Get first page of folders
GET /viewer/api/folders?page=1&page_size=100

# Search with prefix
GET /viewer/api/search?prefix=texture&limit=50

# Get folder tree
GET /viewer/api/folders/tree
```

### Frontend

The explorer.js automatically:
1. Loads resources in pages
2. Shows infinite scroll for non-search browsing
3. Uses search API for queries
4. Renders folder tree from cached data