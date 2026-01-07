import { Component, signal } from '@angular/core';
import { RouterOutlet } from '@angular/router';
import { Start } from './components/start/start';
@Component({
  selector: 'app-root',
  standalone: true,
  imports: [RouterOutlet],
  templateUrl: './app.html',
  styleUrl: './app.scss'
})
export class App {
  protected readonly title = signal('nexus');
}
