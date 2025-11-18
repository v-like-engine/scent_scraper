/**
 * RecommendationList component - displays list of recommendations
 */
import React from 'react';
import { Fragrance, FragranceWithSimilarity } from '../services/api';
import FragranceCard from './FragranceCard';

interface RecommendationListProps {
  fragrances: Fragrance[] | FragranceWithSimilarity[];
  loading?: boolean;
  error?: string | null;
  emptyMessage?: string;
  onFragranceClick?: (id: number) => void;
  onLike?: (id: number) => void;
  onDislike?: (id: number) => void;
}

const RecommendationList: React.FC<RecommendationListProps> = ({
  fragrances,
  loading = false,
  error = null,
  emptyMessage = 'No fragrances found',
  onFragranceClick,
  onLike,
  onDislike,
}) => {
  // Check if fragrances have similarity scores
  const hasSimarity = fragrances.length > 0 && 'similarity' in fragrances[0];

  if (loading) {
    return (
      <div className="flex items-center justify-center py-20">
        <div className="text-center">
          <svg
            className="animate-spin h-12 w-12 text-purple-600 mx-auto mb-4"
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
          <p className="text-gray-600">Loading fragrances...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-red-50 border border-red-200 rounded-lg p-6 text-center">
        <svg
          className="h-12 w-12 text-red-400 mx-auto mb-3"
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={2}
            d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
          />
        </svg>
        <p className="text-red-800 font-medium">{error}</p>
      </div>
    );
  }

  if (fragrances.length === 0) {
    return (
      <div className="text-center py-20">
        <svg
          className="h-16 w-16 text-gray-300 mx-auto mb-4"
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={2}
            d="M9.172 16.172a4 4 0 015.656 0M9 10h.01M15 10h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
          />
        </svg>
        <p className="text-gray-500 text-lg">{emptyMessage}</p>
        <p className="text-gray-400 text-sm mt-2">
          Try adjusting your search or adding more notes
        </p>
      </div>
    );
  }

  return (
    <div>
      {/* Results header */}
      <div className="mb-6">
        <p className="text-gray-600">
          Found <span className="font-semibold text-purple-600">{fragrances.length}</span> fragrance
          {fragrances.length !== 1 ? 's' : ''}
        </p>
      </div>

      {/* Grid of fragrance cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6">
        {fragrances.map((item) => {
          const fragrance = hasSimarity
            ? (item as FragranceWithSimilarity).fragrance
            : (item as Fragrance);
          const similarity = hasSimarity
            ? (item as FragranceWithSimilarity).similarity
            : undefined;

          return (
            <FragranceCard
              key={fragrance.id}
              fragrance={fragrance}
              similarity={similarity}
              onClick={onFragranceClick}
              onLike={onLike}
              onDislike={onDislike}
            />
          );
        })}
      </div>
    </div>
  );
};

export default RecommendationList;
