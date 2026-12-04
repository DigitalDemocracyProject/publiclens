import { importProvidersFrom } from '@angular/core';
import { bootstrapApplication } from '@angular/platform-browser';
import { provideRouter } from '@angular/router';
import { provideAnimations } from '@angular/platform-browser/animations';
import {
  provideClientHydration,
  withEventReplay,
} from '@angular/platform-browser';

import { AppComponent } from './app/app.component';
import { routes } from './app/app-routing.module';
import { provideHttpClient, withFetch } from '@angular/common/http';
import { FeaturesModule } from './app/features/features.module';
import { SharedModule } from './app/shared/shared.module';
import { CoreModule } from './app/core/core.module';

bootstrapApplication(AppComponent, {
  providers: [
    provideRouter(routes),
    provideAnimations(),
    provideHttpClient(withFetch()),
    provideClientHydration(withEventReplay()),
    importProvidersFrom(CoreModule, SharedModule, FeaturesModule),
  ],
}).catch((err) => console.error(err));
