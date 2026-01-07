import { ComponentFixture, TestBed } from '@angular/core/testing';

import { TnpDashboard } from './tnp-dashboard';

describe('TnpDashboard', () => {
  let component: TnpDashboard;
  let fixture: ComponentFixture<TnpDashboard>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [TnpDashboard]
    })
    .compileComponents();

    fixture = TestBed.createComponent(TnpDashboard);
    component = fixture.componentInstance;
    await fixture.whenStable();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
