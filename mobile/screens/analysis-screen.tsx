import { useEffect, useState } from 'react';
import { ActivityIndicator, Button, FlatList, StyleSheet, Text, View } from 'react-native';
import { useVideoPlayer, VideoView } from 'expo-video';
import { auth, base, Connection, request, Session } from '../api';

export default function AnalysisScreen({ connection, id, onBack, onReview }: {
  connection: Connection; id: string; onBack: () => void; onReview: () => void;
}) {
  const [session, setSession] = useState<Session | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [mediaError, setMediaError] = useState('');
  const [reload, setReload] = useState(0);
  const player = useVideoPlayer(null);

  useEffect(() => {
    let active = true;
    setLoading(true); setSession(null); setError(''); setMediaError('');
    request<Session>(connection, `/sessions/${id}`)
      .then(value => { if (active) setSession(value); })
      .catch(e => { if (active) setError(String(e)); })
      .finally(() => { if (active) setLoading(false); });
    async function loadMedia() {
      try { await player.replaceAsync({ uri: `${base(connection)}/sessions/${id}/media`, headers: auth(connection) }); }
      catch (e) { if (active) setMediaError(String(e)); }
    }
    void loadMedia();
    const subscription = player.addListener('statusChange', event => {
      if (active && event.status === 'error') setMediaError(event.error?.message ?? 'Video playback failed');
    });
    return () => { active = false; subscription.remove(); };
  }, [id, connection.url, connection.token, reload, player]);

  const summary = session?.automatic_analysis?.candidate_summary ?? session?.automatic.summary;
  return <FlatList contentContainerStyle={styles.content} contentInsetAdjustmentBehavior="automatic"
    data={session?.automatic.events ?? []} keyExtractor={event => event.id}
    ListHeaderComponent={<View style={styles.header}>
      <Button title="Back to history" onPress={onBack} />
      <Text style={styles.title}>Automatic analysis</Text>
      {loading && <><ActivityIndicator /><Text>Loading analysis…</Text></>}
      {!!error && <Text accessibilityRole="alert" style={styles.error}>{error}</Text>}
      {!loading && <Button title="Reload analysis" onPress={() => setReload(value => value + 1)} />}
      {session && summary && <>
        <View style={styles.notice}>
          <Text style={styles.heading}>Final game statistics unavailable</Text>
          <Text>This model has not been validated for moving-camera games. It can miss shots, count replays, or classify an outcome incorrectly.</Text>
          <Text>Field goals and free throws are not distinguished, so an official FG% cannot be calculated.</Text>
          <Text>No manual review is required to view this report. AI candidates below are experimental, not a verified final score.</Text>
        </View>
        <Text selectable>Uploaded clip: {session.automatic.timebase.duration_seconds.toFixed(1)} seconds</Text>
        <Text selectable>AI candidates: {summary.candidates} · predicted made: {summary.makes} · predicted missed: {summary.misses} · unknown: {summary.unknown}</Text>
        <Text>Final attempts / makes / FG%: unavailable</Text>
        <VideoView player={player} style={styles.video} nativeControls fullscreenOptions={{ enable: true }} />
        {!!mediaError && <Text accessibilityRole="alert" style={styles.error}>{mediaError}</Text>}
        <Text style={styles.heading}>Detected moments</Text>
      </>}
    </View>}
    ListEmptyComponent={!loading && session ? <Text>No shot candidates detected. This does not establish that the video contains no shots.</Text> : undefined}
    renderItem={({ item }) => <View style={styles.card}>
      <Button title={`Watch ${item.contact_seconds.toFixed(2)} s · ${item.outcome}`}
        onPress={() => { player.currentTime = Math.max(0, item.contact_seconds - 1); player.play(); }} />
      <Text>{item.reason}</Text>
    </View>}
    ListFooterComponent={session ? <View style={styles.footer}>
      <Text>Results refer only to the uploaded clip. Current uploads are limited to 120 seconds / 250 MiB; full-match video is not yet supported.</Text>
      <Button title="Optional corrections" onPress={onReview} />
    </View> : undefined}
  />;
}

const styles = StyleSheet.create({
  content: { padding: 20, gap: 16 }, header: { gap: 16 }, footer: { gap: 12 },
  title: { fontSize: 28, fontWeight: '700' }, heading: { fontSize: 19, fontWeight: '600' },
  notice: { backgroundColor: '#fef3c7', padding: 16, borderRadius: 12, gap: 10 },
  video: { height: 240, width: '100%' }, card: { padding: 14, gap: 8, backgroundColor: '#fff', borderRadius: 10 },
  error: { color: '#b91c1c' },
});
