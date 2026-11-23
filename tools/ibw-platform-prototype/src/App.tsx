import { useEffect } from 'react';
import { useAppState } from './store/store';
import { navigate, useRoute } from './router';
import { allowedRoutes, homeRoute, type RouteId } from './roles';
import { Sidebar } from './components/Sidebar';
import { TopBar } from './components/TopBar';
import { DemoGuide } from './components/DemoGuide';
import { Toasts } from './components/ui';
import { Dashboard } from './screens/Dashboard';
import { SharedData } from './screens/SharedData';
import { SpeakerPortal } from './screens/SpeakerPortal';
import { SponsorPortal } from './screens/SponsorPortal';
import { Assets } from './screens/Assets';
import { Review } from './screens/Review';
import { Poster } from './screens/Poster';
import { ShareKits } from './screens/ShareKits';
import { KitPage } from './screens/KitPage';

export function App() {
  const state = useAppState();
  const route = useRoute();
  const id = (route.parts[0] ?? '') as RouteId | 'kit' | '';

  const allowed = allowedRoutes(state.role);
  const isKit = id === 'kit';
  const ok = isKit || allowed.includes(id as RouteId);

  useEffect(() => {
    if (!ok) navigate('/' + homeRoute(state.role));
  }, [ok, state.role]);

  if (isKit) {
    return (
      <>
        <KitPage token={route.parts[1] ?? ''} />
        <Toasts />
      </>
    );
  }

  let screen = null;
  if (ok) {
    switch (id) {
      case 'dashboard': screen = <Dashboard />; break;
      case 'data': screen = <SharedData tab={route.parts[1]} />; break;
      case 'speaker': screen = <SpeakerPortal />; break;
      case 'sponsor': screen = <SponsorPortal />; break;
      case 'assets': screen = <Assets query={route.query} />; break;
      case 'review': screen = <Review focus={route.query.get('id')} />; break;
      case 'poster': screen = <Poster />; break;
      case 'kits': screen = <ShareKits />; break;
    }
  }

  return (
    <div className="app">
      <Sidebar active={id as RouteId} />
      <div className="main">
        <TopBar />
        <main className="content" key={state.role + id + '?' + route.query.toString()}>
          {screen}
        </main>
      </div>
      <DemoGuide />
      <Toasts />
    </div>
  );
}
