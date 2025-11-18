/**
 * FragranceCard component - displays fragrance information in a card
 */
import React from 'react';
import { Fragrance, MainAccord } from '../services/api';

interface FragranceCardProps {
  fragrance: Fragrance;
  similarity?: number;
  onLike?: (id: number) => void;
  onDislike?: (id: number) => void;
  onClick?: (id: number) => void;
}

const FragranceCard: React.FC<FragranceCardProps> = ({
  fragrance,
  similarity,
  onLike,
  onDislike,
  onClick,
}) => {
  const handleCardClick = () => {
    if (onClick) {
      onClick(fragrance.id);
    }
  };

  const handleLike = (e: React.MouseEvent) => {
    e.stopPropagation();
    if (onLike) {
      onLike(fragrance.id);
    }
  };

  const handleDislike = (e: React.MouseEvent) => {
    e.stopPropagation();
    if (onDislike) {
      onDislike(fragrance.id);
    }
  };

  const getGenderBadgeColor = (gender?: string) => {
    switch (gender) {
      case 'male':
        return 'bg-blue-100 text-blue-800';
      case 'female':
        return 'bg-pink-100 text-pink-800';
      case 'unisex':
        return 'bg-purple-100 text-purple-800';
      default:
        return 'bg-gray-100 text-gray-800';
    }
  };

  const getAccordColor = (accordName: string): string => {
    const colors: { [key: string]: string } = {
      fresh: 'bg-cyan-200',
      citrus: 'bg-yellow-200',
      floral: 'bg-pink-200',
      fruity: 'bg-red-200',
      sweet: 'bg-orange-200',
      woody: 'bg-amber-700',
      spicy: 'bg-red-700',
      oriental: 'bg-purple-700',
      green: 'bg-green-300',
      aquatic: 'bg-blue-300',
      aromatic: 'bg-teal-300',
      amber: 'bg-amber-500',
      leather: 'bg-stone-700',
      powdery: 'bg-pink-100',
      musky: 'bg-stone-400',
      vanilla: 'bg-yellow-100',
    };

    const lowerName = accordName.toLowerCase();
    for (const key in colors) {
      if (lowerName.includes(key)) {
        return colors[key];
      }
    }
    return 'bg-gray-300';
  };

  return (
    <div
      className="bg-white rounded-lg shadow-md hover:shadow-xl transition-shadow duration-200 overflow-hidden cursor-pointer"
      onClick={handleCardClick}
    >
      {/* Image */}
      <div className="relative h-48 bg-gradient-to-br from-purple-50 to-pink-50 flex items-center justify-center">
        {fragrance.image_url ? (
          <img
            src={fragrance.image_url}
            alt={fragrance.name}
            className="h-full w-full object-cover"
          />
        ) : (
          <div className="text-gray-400 text-6xl">
            <svg
              className="w-24 h-24"
              fill="currentColor"
              viewBox="0 0 20 20"
            >
              <path d="M10 2a6 6 0 00-6 6v3.586l-.707.707A1 1 0 004 14h12a1 1 0 00.707-1.707L16 11.586V8a6 6 0 00-6-6zM10 18a3 3 0 01-3-3h6a3 3 0 01-3 3z" />
            </svg>
          </div>
        )}
        {/* Similarity badge */}
        {similarity !== undefined && (
          <div className="absolute top-2 right-2 bg-purple-600 text-white px-3 py-1 rounded-full text-sm font-semibold shadow-lg">
            {(similarity * 100).toFixed(0)}% match
          </div>
        )}
      </div>

      {/* Content */}
      <div className="p-4">
        {/* Header */}
        <div className="mb-2">
          <h3 className="text-lg font-bold text-gray-900 truncate">
            {fragrance.name}
          </h3>
          <p className="text-sm text-gray-600">{fragrance.brand}</p>
        </div>

        {/* Metadata */}
        <div className="flex items-center gap-2 mb-3 flex-wrap">
          {fragrance.year && (
            <span className="text-xs text-gray-500">{fragrance.year}</span>
          )}
          {fragrance.gender && (
            <span
              className={`text-xs px-2 py-1 rounded-full ${getGenderBadgeColor(
                fragrance.gender
              )}`}
            >
              {fragrance.gender}
            </span>
          )}
          {fragrance.rating && (
            <div className="flex items-center gap-1">
              <svg
                className="w-4 h-4 text-yellow-400"
                fill="currentColor"
                viewBox="0 0 20 20"
              >
                <path d="M9.049 2.927c.3-.921 1.603-.921 1.902 0l1.07 3.292a1 1 0 00.95.69h3.462c.969 0 1.371 1.24.588 1.81l-2.8 2.034a1 1 0 00-.364 1.118l1.07 3.292c.3.921-.755 1.688-1.54 1.118l-2.8-2.034a1 1 0 00-1.175 0l-2.8 2.034c-.784.57-1.838-.197-1.539-1.118l1.07-3.292a1 1 0 00-.364-1.118L2.98 8.72c-.783-.57-.38-1.81.588-1.81h3.461a1 1 0 00.951-.69l1.07-3.292z" />
              </svg>
              <span className="text-xs text-gray-700 font-medium">
                {fragrance.rating.toFixed(1)}
              </span>
              <span className="text-xs text-gray-400">
                ({fragrance.votes})
              </span>
            </div>
          )}
        </div>

        {/* Main Accords */}
        {fragrance.main_accords && fragrance.main_accords.length > 0 && (
          <div className="mb-3">
            <p className="text-xs text-gray-500 mb-1">Main Accords:</p>
            <div className="space-y-1">
              {fragrance.main_accords.slice(0, 3).map((accord, idx) => (
                <div key={idx} className="flex items-center gap-2">
                  <div className="flex-1 bg-gray-200 rounded-full h-2 overflow-hidden">
                    <div
                      className={`h-full ${getAccordColor(accord.name)}`}
                      style={{ width: `${accord.intensity * 100}%` }}
                    />
                  </div>
                  <span className="text-xs text-gray-600 min-w-fit">
                    {accord.name}
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Perfumer */}
        {fragrance.perfumer && (
          <p className="text-xs text-gray-500 mb-3 truncate">
            by {fragrance.perfumer}
          </p>
        )}

        {/* Action buttons */}
        {(onLike || onDislike) && (
          <div className="flex gap-2 pt-2 border-t border-gray-100">
            {onDislike && (
              <button
                onClick={handleDislike}
                className="flex-1 px-3 py-2 bg-gray-100 hover:bg-red-100 text-gray-700 hover:text-red-700 rounded-lg transition-colors duration-200 text-sm font-medium"
              >
                Dislike
              </button>
            )}
            {onLike && (
              <button
                onClick={handleLike}
                className="flex-1 px-3 py-2 bg-purple-100 hover:bg-purple-600 text-purple-700 hover:text-white rounded-lg transition-colors duration-200 text-sm font-medium"
              >
                Like
              </button>
            )}
          </div>
        )}
      </div>
    </div>
  );
};

export default FragranceCard;
