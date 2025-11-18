/**
 * PyramidInput component - input custom scent pyramid
 */
import React, { useState } from 'react';
import { PyramidInput as PyramidData, recommendByPyramid, FragranceWithSimilarity } from '../services/api';

interface PyramidInputProps {
  onResults: (results: FragranceWithSimilarity[]) => void;
  onLoading?: (loading: boolean) => void;
  onError?: (error: string | null) => void;
}

const COMMON_NOTES = {
  citrus: ['Bergamot', 'Lemon', 'Orange', 'Grapefruit', 'Mandarin'],
  floral: ['Rose', 'Jasmine', 'Lavender', 'Iris', 'Ylang-Ylang', 'Violet'],
  fruity: ['Apple', 'Pear', 'Peach', 'Blackcurrant', 'Raspberry', 'Plum'],
  spicy: ['Cinnamon', 'Cardamom', 'Pink Pepper', 'Black Pepper', 'Ginger'],
  woody: ['Sandalwood', 'Cedarwood', 'Vetiver', 'Patchouli', 'Oakmoss'],
  oriental: ['Vanilla', 'Amber', 'Tonka Bean', 'Musk', 'Incense'],
  fresh: ['Mint', 'Basil', 'Sage', 'Eucalyptus', 'Sea Notes'],
};

const PyramidInput: React.FC<PyramidInputProps> = ({
  onResults,
  onLoading,
  onError,
}) => {
  const [topNotes, setTopNotes] = useState<string[]>([]);
  const [heartNotes, setHeartNotes] = useState<string[]>([]);
  const [baseNotes, setBaseNotes] = useState<string[]>([]);
  const [customNote, setCustomNote] = useState('');
  const [activePosition, setActivePosition] = useState<'top' | 'heart' | 'base'>('top');
  const [isSearching, setIsSearching] = useState(false);

  const addNote = (note: string, position: 'top' | 'heart' | 'base') => {
    const trimmedNote = note.trim();
    if (!trimmedNote) return;

    switch (position) {
      case 'top':
        if (!topNotes.includes(trimmedNote)) {
          setTopNotes([...topNotes, trimmedNote]);
        }
        break;
      case 'heart':
        if (!heartNotes.includes(trimmedNote)) {
          setHeartNotes([...heartNotes, trimmedNote]);
        }
        break;
      case 'base':
        if (!baseNotes.includes(trimmedNote)) {
          setBaseNotes([...baseNotes, trimmedNote]);
        }
        break;
    }
  };

  const removeNote = (note: string, position: 'top' | 'heart' | 'base') => {
    switch (position) {
      case 'top':
        setTopNotes(topNotes.filter((n) => n !== note));
        break;
      case 'heart':
        setHeartNotes(heartNotes.filter((n) => n !== note));
        break;
      case 'base':
        setBaseNotes(baseNotes.filter((n) => n !== note));
        break;
    }
  };

  const handleCustomNoteSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (customNote.trim()) {
      addNote(customNote, activePosition);
      setCustomNote('');
    }
  };

  const handleSearch = async () => {
    if (topNotes.length === 0 && heartNotes.length === 0 && baseNotes.length === 0) {
      if (onError) onError('Please add at least one note to any position');
      return;
    }

    setIsSearching(true);
    if (onLoading) onLoading(true);
    if (onError) onError(null);

    try {
      const pyramid: PyramidData = {
        top_notes: topNotes,
        heart_notes: heartNotes,
        base_notes: baseNotes,
      };

      const response = await recommendByPyramid(pyramid, 12, 0.0);
      onResults(response.recommendations);
    } catch (error: any) {
      const errorMessage = error.response?.data?.detail || 'Recommendation failed';
      if (onError) onError(errorMessage);
      console.error('Recommendation error:', error);
    } finally {
      setIsSearching(false);
      if (onLoading) onLoading(false);
    }
  };

  const handleClear = () => {
    setTopNotes([]);
    setHeartNotes([]);
    setBaseNotes([]);
    onResults([]);
    if (onError) onError(null);
  };

  const renderNotesList = (notes: string[], position: 'top' | 'heart' | 'base', label: string, colorClass: string) => (
    <div className="space-y-2">
      <h3 className={`text-sm font-semibold ${colorClass}`}>{label}</h3>
      <div className="min-h-[60px] p-3 bg-gray-50 rounded-lg border-2 border-dashed border-gray-200">
        {notes.length === 0 ? (
          <p className="text-sm text-gray-400 italic">No notes selected</p>
        ) : (
          <div className="flex flex-wrap gap-2">
            {notes.map((note) => (
              <span
                key={note}
                className="inline-flex items-center gap-1 px-3 py-1 bg-white border border-gray-300 rounded-full text-sm"
              >
                {note}
                <button
                  onClick={() => removeNote(note, position)}
                  className="text-gray-400 hover:text-red-600 ml-1"
                >
                  ×
                </button>
              </span>
            ))}
          </div>
        )}
      </div>
    </div>
  );

  return (
    <div className="space-y-6">
      {/* Pyramid visual */}
      <div className="bg-white rounded-xl shadow-md p-6">
        <h2 className="text-xl font-bold mb-4 text-gray-900">
          Build Your Scent Pyramid
        </h2>

        <div className="space-y-4">
          {/* Top Notes */}
          {renderNotesList(topNotes, 'top', 'Top Notes (Opening)', 'text-yellow-600')}

          {/* Heart Notes */}
          {renderNotesList(heartNotes, 'heart', 'Heart Notes (Core)', 'text-pink-600')}

          {/* Base Notes */}
          {renderNotesList(baseNotes, 'base', 'Base Notes (Foundation)', 'text-amber-700')}
        </div>

        {/* Action buttons */}
        <div className="flex gap-3 mt-6">
          <button
            onClick={handleClear}
            className="px-4 py-2 bg-gray-200 hover:bg-gray-300 text-gray-700 rounded-lg transition-colors duration-200"
          >
            Clear All
          </button>
          <button
            onClick={handleSearch}
            disabled={isSearching || (topNotes.length === 0 && heartNotes.length === 0 && baseNotes.length === 0)}
            className="flex-1 px-6 py-2 bg-purple-600 hover:bg-purple-700 disabled:bg-gray-300 text-white font-medium rounded-lg transition-colors duration-200 disabled:cursor-not-allowed"
          >
            {isSearching ? (
              <span className="flex items-center justify-center gap-2">
                <svg className="animate-spin h-5 w-5" fill="none" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                </svg>
                Searching...
              </span>
            ) : (
              'Find Similar Fragrances'
            )}
          </button>
        </div>
      </div>

      {/* Note selector */}
      <div className="bg-white rounded-xl shadow-md p-6">
        <h3 className="text-lg font-semibold mb-4 text-gray-900">Add Notes</h3>

        {/* Position selector */}
        <div className="flex gap-2 mb-4">
          <button
            onClick={() => setActivePosition('top')}
            className={`px-4 py-2 rounded-lg transition-colors duration-200 ${
              activePosition === 'top'
                ? 'bg-yellow-100 text-yellow-800 border-2 border-yellow-400'
                : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
            }`}
          >
            Top
          </button>
          <button
            onClick={() => setActivePosition('heart')}
            className={`px-4 py-2 rounded-lg transition-colors duration-200 ${
              activePosition === 'heart'
                ? 'bg-pink-100 text-pink-800 border-2 border-pink-400'
                : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
            }`}
          >
            Heart
          </button>
          <button
            onClick={() => setActivePosition('base')}
            className={`px-4 py-2 rounded-lg transition-colors duration-200 ${
              activePosition === 'base'
                ? 'bg-amber-100 text-amber-800 border-2 border-amber-400'
                : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
            }`}
          >
            Base
          </button>
        </div>

        {/* Custom note input */}
        <form onSubmit={handleCustomNoteSubmit} className="mb-4">
          <div className="flex gap-2">
            <input
              type="text"
              value={customNote}
              onChange={(e) => setCustomNote(e.target.value)}
              placeholder="Enter custom note..."
              className="flex-1 px-4 py-2 border-2 border-gray-200 rounded-lg focus:outline-none focus:border-purple-500"
            />
            <button
              type="submit"
              className="px-6 py-2 bg-purple-600 hover:bg-purple-700 text-white font-medium rounded-lg transition-colors duration-200"
            >
              Add
            </button>
          </div>
        </form>

        {/* Common notes suggestions */}
        <div className="space-y-3">
          {Object.entries(COMMON_NOTES).map(([category, notes]) => (
            <div key={category}>
              <p className="text-xs text-gray-500 uppercase mb-1">{category}</p>
              <div className="flex flex-wrap gap-2">
                {notes.map((note) => (
                  <button
                    key={note}
                    onClick={() => addNote(note, activePosition)}
                    className="px-3 py-1 bg-gray-100 hover:bg-purple-100 text-gray-700 hover:text-purple-700 rounded-full text-sm transition-colors duration-200"
                  >
                    + {note}
                  </button>
                ))}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

export default PyramidInput;
