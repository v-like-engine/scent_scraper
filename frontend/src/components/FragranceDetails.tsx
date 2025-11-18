/**
 * FragranceDetails component - modal showing detailed fragrance information
 */
import React, { useEffect, useState } from 'react';
import { getFragranceById, getSimilarFragrances, FragranceDetail, FragranceWithSimilarity } from '../services/api';

interface FragranceDetailsProps {
  fragranceId: number;
  onClose: () => void;
  onFragranceClick?: (id: number) => void;
}

const FragranceDetails: React.FC<FragranceDetailsProps> = ({
  fragranceId,
  onClose,
  onFragranceClick,
}) => {
  const [fragrance, setFragrance] = useState<FragranceDetail | null>(null);
  const [similar, setSimilar] = useState<FragranceWithSimilarity[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchData = async () => {
      setLoading(true);
      setError(null);

      try {
        const [fragranceData, similarData] = await Promise.all([
          getFragranceById(fragranceId),
          getSimilarFragrances(fragranceId, 6),
        ]);

        setFragrance(fragranceData);
        setSimilar(similarData.recommendations);
      } catch (err: any) {
        setError(err.response?.data?.detail || 'Failed to load fragrance details');
        console.error('Error fetching fragrance:', err);
      } finally {
        setLoading(false);
      }
    };

    fetchData();
  }, [fragranceId]);

  const handleBackdropClick = (e: React.MouseEvent) => {
    if (e.target === e.currentTarget) {
      onClose();
    }
  };

  const getAccordColor = (accordName: string): string => {
    const colors: { [key: string]: string } = {
      fresh: 'bg-cyan-500',
      citrus: 'bg-yellow-400',
      floral: 'bg-pink-400',
      fruity: 'bg-red-400',
      sweet: 'bg-orange-400',
      woody: 'bg-amber-700',
      spicy: 'bg-red-700',
      oriental: 'bg-purple-700',
      green: 'bg-green-400',
      aquatic: 'bg-blue-400',
      aromatic: 'bg-teal-400',
    };

    const lowerName = accordName.toLowerCase();
    for (const key in colors) {
      if (lowerName.includes(key)) {
        return colors[key];
      }
    }
    return 'bg-gray-400';
  };

  return (
    <div
      className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4 overflow-y-auto"
      onClick={handleBackdropClick}
    >
      <div className="bg-white rounded-2xl shadow-2xl max-w-4xl w-full max-h-[90vh] overflow-y-auto">
        {/* Close button */}
        <button
          onClick={onClose}
          className="absolute top-4 right-4 p-2 bg-white rounded-full shadow-lg hover:bg-gray-100 transition-colors duration-200"
        >
          <svg className="h-6 w-6 text-gray-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>

        {loading ? (
          <div className="flex items-center justify-center py-20">
            <svg className="animate-spin h-12 w-12 text-purple-600" fill="none" viewBox="0 0 24 24">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
            </svg>
          </div>
        ) : error ? (
          <div className="p-8 text-center">
            <p className="text-red-600">{error}</p>
          </div>
        ) : fragrance ? (
          <div className="p-8">
            {/* Header */}
            <div className="flex gap-6 mb-8">
              {/* Image */}
              <div className="w-48 h-48 flex-shrink-0 bg-gradient-to-br from-purple-50 to-pink-50 rounded-lg flex items-center justify-center overflow-hidden">
                {fragrance.image_url ? (
                  <img src={fragrance.image_url} alt={fragrance.name} className="w-full h-full object-cover" />
                ) : (
                  <svg className="w-24 h-24 text-gray-300" fill="currentColor" viewBox="0 0 20 20">
                    <path d="M10 2a6 6 0 00-6 6v3.586l-.707.707A1 1 0 004 14h12a1 1 0 00.707-1.707L16 11.586V8a6 6 0 00-6-6zM10 18a3 3 0 01-3-3h6a3 3 0 01-3 3z" />
                  </svg>
                )}
              </div>

              {/* Info */}
              <div className="flex-1">
                <h1 className="text-3xl font-bold text-gray-900 mb-2">{fragrance.name}</h1>
                <p className="text-xl text-gray-600 mb-4">{fragrance.brand}</p>

                <div className="flex flex-wrap gap-3 mb-4">
                  {fragrance.year && (
                    <span className="px-3 py-1 bg-gray-100 text-gray-700 rounded-full text-sm">
                      {fragrance.year}
                    </span>
                  )}
                  {fragrance.gender && (
                    <span className="px-3 py-1 bg-purple-100 text-purple-700 rounded-full text-sm capitalize">
                      {fragrance.gender}
                    </span>
                  )}
                  {fragrance.rating && (
                    <div className="flex items-center gap-1 px-3 py-1 bg-yellow-50 rounded-full">
                      <svg className="w-4 h-4 text-yellow-500" fill="currentColor" viewBox="0 0 20 20">
                        <path d="M9.049 2.927c.3-.921 1.603-.921 1.902 0l1.07 3.292a1 1 0 00.95.69h3.462c.969 0 1.371 1.24.588 1.81l-2.8 2.034a1 1 0 00-.364 1.118l1.07 3.292c.3.921-.755 1.688-1.54 1.118l-2.8-2.034a1 1 0 00-1.175 0l-2.8 2.034c-.784.57-1.838-.197-1.539-1.118l1.07-3.292a1 1 0 00-.364-1.118L2.98 8.72c-.783-.57-.38-1.81.588-1.81h3.461a1 1 0 00.951-.69l1.07-3.292z" />
                      </svg>
                      <span className="text-sm font-medium text-yellow-700">{fragrance.rating.toFixed(1)}</span>
                      <span className="text-xs text-gray-500">({fragrance.votes} votes)</span>
                    </div>
                  )}
                </div>

                {fragrance.perfumer && (
                  <p className="text-gray-600 mb-2">
                    <span className="font-medium">Perfumer:</span> {fragrance.perfumer}
                  </p>
                )}

                <a
                  href={fragrance.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1 text-purple-600 hover:text-purple-700 text-sm"
                >
                  View on Fragrantica
                  <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
                  </svg>
                </a>
              </div>
            </div>

            {/* Description */}
            {fragrance.description && (
              <div className="mb-8">
                <h2 className="text-lg font-semibold mb-2">Description</h2>
                <p className="text-gray-700 leading-relaxed">{fragrance.description}</p>
              </div>
            )}

            {/* Main Accords */}
            {fragrance.main_accords && fragrance.main_accords.length > 0 && (
              <div className="mb-8">
                <h2 className="text-lg font-semibold mb-3">Main Accords</h2>
                <div className="space-y-2">
                  {fragrance.main_accords.map((accord, idx) => (
                    <div key={idx} className="flex items-center gap-3">
                      <span className="w-24 text-sm text-gray-700 font-medium">{accord.name}</span>
                      <div className="flex-1 h-8 bg-gray-100 rounded-full overflow-hidden">
                        <div
                          className={`h-full ${getAccordColor(accord.name)} transition-all duration-500`}
                          style={{ width: `${accord.intensity * 100}%` }}
                        />
                      </div>
                      <span className="text-sm text-gray-500 w-12 text-right">
                        {(accord.intensity * 100).toFixed(0)}%
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Notes Pyramid */}
            {fragrance.notes && (
              <div className="mb-8">
                <h2 className="text-lg font-semibold mb-4">Scent Pyramid</h2>
                <div className="space-y-4">
                  {/* Top Notes */}
                  {fragrance.notes.top && fragrance.notes.top.length > 0 && (
                    <div>
                      <h3 className="text-sm font-semibold text-yellow-700 mb-2">Top Notes</h3>
                      <div className="flex flex-wrap gap-2">
                        {fragrance.notes.top.map((note, idx) => (
                          <span
                            key={idx}
                            className="px-3 py-1 bg-yellow-50 border border-yellow-200 text-yellow-800 rounded-full text-sm"
                          >
                            {note}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Heart Notes */}
                  {fragrance.notes.heart && fragrance.notes.heart.length > 0 && (
                    <div>
                      <h3 className="text-sm font-semibold text-pink-700 mb-2">Heart Notes</h3>
                      <div className="flex flex-wrap gap-2">
                        {fragrance.notes.heart.map((note, idx) => (
                          <span
                            key={idx}
                            className="px-3 py-1 bg-pink-50 border border-pink-200 text-pink-800 rounded-full text-sm"
                          >
                            {note}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Base Notes */}
                  {fragrance.notes.base && fragrance.notes.base.length > 0 && (
                    <div>
                      <h3 className="text-sm font-semibold text-amber-800 mb-2">Base Notes</h3>
                      <div className="flex flex-wrap gap-2">
                        {fragrance.notes.base.map((note, idx) => (
                          <span
                            key={idx}
                            className="px-3 py-1 bg-amber-50 border border-amber-200 text-amber-900 rounded-full text-sm"
                          >
                            {note}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              </div>
            )}

            {/* Similar Fragrances */}
            {similar.length > 0 && (
              <div>
                <h2 className="text-lg font-semibold mb-4">Similar Fragrances</h2>
                <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
                  {similar.map(({ fragrance: simFrag, similarity }) => (
                    <div
                      key={simFrag.id}
                      onClick={() => {
                        onClose();
                        if (onFragranceClick) onFragranceClick(simFrag.id);
                      }}
                      className="p-3 border border-gray-200 rounded-lg hover:border-purple-300 hover:shadow-md cursor-pointer transition-all duration-200"
                    >
                      <div className="flex items-center justify-between mb-2">
                        <p className="text-sm font-medium text-gray-900 truncate flex-1">
                          {simFrag.name}
                        </p>
                        <span className="text-xs text-purple-600 ml-2">
                          {(similarity * 100).toFixed(0)}%
                        </span>
                      </div>
                      <p className="text-xs text-gray-600 truncate">{simFrag.brand}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        ) : null}
      </div>
    </div>
  );
};

export default FragranceDetails;
