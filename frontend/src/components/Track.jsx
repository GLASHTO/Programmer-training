import { membersCount } from '../format.js'

/** Дорожки гонки: положение номера — доля сданных задач. */
export default function Track({ racers, total, meId, showOnline }) {
  return (
    <ol className="track" aria-label={`На дорожках ${membersCount(racers.length)}`}>
      {racers.map((racer, index) => (
        <li key={racer.user_id} className={racer.user_id === meId ? 'lane me' : 'lane'}>
          <span className="lane-name">
            {showOnline && (
              <i
                className={racer.online ? 'dot on' : 'dot'}
                title={racer.online ? 'На связи' : 'Не в сети'}
              />
            )}
            {racer.username}
          </span>
          <span className="lane-run" style={{ '--done': total ? racer.completed / total : 0, '--total': total }}>
            <span className="bib">{index + 1}</span>
          </span>
          <span className="lane-score">
            {racer.score}
            <small>
              {racer.completed} из {total}
            </small>
          </span>
        </li>
      ))}
    </ol>
  )
}
