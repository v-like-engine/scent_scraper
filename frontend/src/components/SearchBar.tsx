/**
 * SearchBar component - search for fragrances
 */
import React, { useState, useEffect } from 'react';
import { searchFragrances, Fragrance } from '../services/api';

interface SearchBarProps {
  onResults: (results: Fragrance[]) => void;
  onLoading?: (loading: boolean) => void;
  onError?: (error: string | null) => void;
}

const SearchBar: React.FC<SearchBarProps> = ({
  onResults,
  onLoading,
  onError,
}) => {
  const [query, setQuery] = useState('');
  const [isSearching, setIsSearching] = useState(false);

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();

    if (!query.trim()) {
      return;
    }

    setIsSearching(true);
    if (onLoading) onLoading(true);
    if (onError) onError(null);

    try {
      const response = await searchFragrances(query, 20);
      onResults(response.results);
    } catch (error: any) {
      const errorMessage = error.response?.data?.detail || 'Search failed';
      if (onError) onError(errorMessage);
      console.error('Search error:', error);
    } finally {
      setIsSearching(false);
      if (onLoading) onLoading(false);
    }
  };

  const handleClear = () => {
    setQuery('');
    onResults([]);
    if (onError) onError(null);
  };

  return (
    <div className="w-full">
      <form onSubmit={handleSearch} className="relative">
        <div className="relative">
          {/* Search icon */}
          <div className="absolute inset-y-0 left-0 pl-4 flex items-center pointer-events-none">
            <svg
              className="h-5 w-5 text-gray-400"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"
              />
            </svg>
          </div>

          {/* Input field */}
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search fragrances by name or brand..."
            className="w-full pl-12 pr-24 py-4 text-lg border-2 border-gray-200 rounded-xl focus:outline-none focus:border-purple-500 transition-colors duration-200"
            disabled={isSearching}
          />

          {/* Clear button */}
          {query && (
            <button
              type="button"
              onClick={handleClear}
              className="absolute inset-y-0 right-24 flex items-center pr-3 text-gray-400 hover:text-gray-600"
            >
              <svg
                className="h-5 w-5"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M6 18L18 6M6 6l12 12"
                />
              </svg>
            </button>
          )}

          {/* Search button */}
          <button
            type="submit"
            disabled={!query.trim() || isSearching}
            className="absolute inset-y-0 right-0 px-6 bg-purple-600 hover:bg-purple-700 disabled:bg-gray-300 text-white font-medium rounded-r-xl transition-colors duration-200 disabled:cursor-not-allowed"
          >
            {isSearching ? (
              <svg
                className="animate-spin h-5 w-5"
                fill="none"
                viewBox="0 0 24 24"
              >
                <circle
                  className="opacity-25"
                  cx="12"
                  cy="12"
                  r="10"
                  stroke="currentColor"
                  strokeWidth="4"
                />
                <path
                  className="opacity-75"
                  fill="currentColor"
                  d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
                />
              </svg>
            ) : (
              'Search'
            )}
          </button>
        </div>
      </form>

      {/* Quick suggestions */}
      <div className="mt-3 flex flex-wrap gap-2">
        <p className="text-sm text-gray-500 w-full mb-1">Popular searches:</p>
        {['Dior Sauvage', 'Chanel No 5', 'Creed Aventus', 'Tom Ford'].map(
          (suggestion) => (
            <button
              key={suggestion}
              onClick={() => {
                setQuery(suggestion);
                setTimeout(() => {
                  handleSearch({ preventDefault: () => {} } as React.FormEvent);
                }, 100);
              }}
              className="px-3 py-1 bg-gray-100 hover:bg-purple-100 text-gray-700 hover:text-purple-700 rounded-full text-sm transition-colors duration-200"
            >
              {suggestion}
            </button>
          )
        )}
      </div>
    </div>
  );
};

export default SearchBar;
