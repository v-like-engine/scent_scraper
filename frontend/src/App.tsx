/**
 * Main App component
 */
import React, { useState, useEffect } from 'react';
import SearchBar from './components/SearchBar';
import PyramidInput from './components/PyramidInput';
import RecommendationList from './components/RecommendationList';
import FragranceDetails from './components/FragranceDetails';
import { Fragrance, FragranceWithSimilarity, addPreference } from './services/api';
import './index.css';

type Tab = 'search' | 'pyramid' | 'preferences';

function App() {
  const [activeTab, setActiveTab] = useState<Tab>('search');
  const [searchResults, setSearchResults] = useState<Fragrance[]>([]);
  const [pyramidResults, setPyramidResults] = useState<FragranceWithSimilarity[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedFragranceId, setSelectedFragranceId] = useState<number | null>(null);
  const [sessionId, setSessionId] = useState<string>('');
  const [likedFragrances, setLikedFragrances] = useState<number[]>([]);

  // Generate session ID on mount
  useEffect(() => {
    const id = localStorage.getItem('sessionId') || `session_${Date.now()}_${Math.random()}`;
    localStorage.setItem('sessionId', id);
    setSessionId(id);

    // Load liked fragrances from localStorage
    const liked = localStorage.getItem('likedFragrances');
    if (liked) {
      setLikedFragrances(JSON.parse(liked));
    }
  }, []);

  const handleLike = async (fragranceId: number) => {
    try {
      await addPreference(fragranceId, 5, sessionId);
      const newLiked = [...likedFragrances, fragranceId];
      setLikedFragrances(newLiked);
      localStorage.setItem('likedFragrances', JSON.stringify(newLiked));
    } catch (err) {
      console.error('Failed to add preference:', err);
    }
  };

  const handleDislike = async (fragranceId: number) => {
    try {
      await addPreference(fragranceId, 1, sessionId);
    } catch (err) {
      console.error('Failed to add preference:', err);
    }
  };

  const handleFragranceClick = (id: number) => {
    setSelectedFragranceId(id);
  };

  const handleCloseDetails = () => {
    setSelectedFragranceId(null);
  };

  const renderTabButton = (tab: Tab, label: string, icon: React.ReactNode) => (
    <button
      onClick={() => {
        setActiveTab(tab);
        setError(null);
      }}
      className={`flex-1 px-6 py-4 font-medium transition-all duration-200 ${
        activeTab === tab
          ? 'bg-white text-purple-700 border-b-2 border-purple-600 shadow-sm'
          : 'bg-purple-50 text-gray-600 hover:bg-purple-100'
      }`}
    >
      <div className="flex items-center justify-center gap-2">
        {icon}
        <span>{label}</span>
      </div>
    </button>
  );

  return (
    <div className="min-h-screen bg-gradient-to-br from-purple-50 to-pink-50">
      {/* Header */}
      <header className="bg-white shadow-md">
        <div className="container mx-auto px-6 py-6">
          <h1 className="text-4xl font-bold text-transparent bg-clip-text bg-gradient-to-r from-purple-600 to-pink-600">
            Fragrance Recommender
          </h1>
          <p className="text-gray-600 mt-2">
            Discover your perfect scent through intelligent recommendations
          </p>
        </div>
      </header>

      {/* Tabs */}
      <div className="container mx-auto px-6 mt-6">
        <div className="bg-purple-50 rounded-t-xl overflow-hidden flex">
          {renderTabButton(
            'search',
            'Search',
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
            </svg>
          )}
          {renderTabButton(
            'pyramid',
            'Custom Pyramid',
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10" />
            </svg>
          )}
          {renderTabButton(
            'preferences',
            'My Preferences',
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4.318 6.318a4.5 4.5 0 000 6.364L12 20.364l7.682-7.682a4.5 4.5 0 00-6.364-6.364L12 7.636l-1.318-1.318a4.5 4.5 0 00-6.364 0z" />
            </svg>
          )}
        </div>
      </div>

      {/* Main content */}
      <main className="container mx-auto px-6 pb-12">
        <div className="bg-white rounded-b-xl rounded-tr-xl shadow-lg p-6 mb-6">
          {/* Search Tab */}
          {activeTab === 'search' && (
            <div>
              <SearchBar
                onResults={setSearchResults}
                onLoading={setLoading}
                onError={setError}
              />
            </div>
          )}

          {/* Pyramid Tab */}
          {activeTab === 'pyramid' && (
            <div>
              <PyramidInput
                onResults={setPyramidResults}
                onLoading={setLoading}
                onError={setError}
              />
            </div>
          )}

          {/* Preferences Tab */}
          {activeTab === 'preferences' && (
            <div className="text-center py-12">
              <svg
                className="w-16 h-16 text-purple-300 mx-auto mb-4"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M4.318 6.318a4.5 4.5 0 000 6.364L12 20.364l7.682-7.682a4.5 4.5 0 00-6.364-6.364L12 7.636l-1.318-1.318a4.5 4.5 0 00-6.364 0z"
                />
              </svg>
              <h2 className="text-2xl font-bold text-gray-900 mb-2">
                Your Liked Fragrances
              </h2>
              <p className="text-gray-600 mb-4">
                You've liked {likedFragrances.length} fragrance{likedFragrances.length !== 1 ? 's' : ''}
              </p>
              <p className="text-gray-500 text-sm">
                Like fragrances from search or pyramid results to see personalized recommendations here
              </p>
            </div>
          )}
        </div>

        {/* Results */}
        <div>
          {activeTab === 'search' && (
            <RecommendationList
              fragrances={searchResults}
              loading={loading}
              error={error}
              emptyMessage="Search for fragrances to get started"
              onFragranceClick={handleFragranceClick}
              onLike={handleLike}
              onDislike={handleDislike}
            />
          )}

          {activeTab === 'pyramid' && (
            <RecommendationList
              fragrances={pyramidResults}
              loading={loading}
              error={error}
              emptyMessage="Build your scent pyramid to find similar fragrances"
              onFragranceClick={handleFragranceClick}
              onLike={handleLike}
              onDislike={handleDislike}
            />
          )}
        </div>
      </main>

      {/* Footer */}
      <footer className="bg-white border-t border-gray-200 py-6">
        <div className="container mx-auto px-6 text-center text-gray-600 text-sm">
          <p>
            Powered by Fragrantica data · Built with React, FastAPI, and Machine Learning
          </p>
        </div>
      </footer>

      {/* Fragrance Details Modal */}
      {selectedFragranceId && (
        <FragranceDetails
          fragranceId={selectedFragranceId}
          onClose={handleCloseDetails}
          onFragranceClick={handleFragranceClick}
        />
      )}
    </div>
  );
}

export default App;
